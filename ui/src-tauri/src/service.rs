//! Runs the API and worker as launchd agents, so they keep running without the app.
//!
//! Each backend version has its own folder, and the agents use the one that `current`
//! links to. Updating doesn't replace files that are in use or reload the agents, which
//! would interrupt a run.

use std::{
    fs, io,
    os::unix::fs::symlink,
    path::{Path, PathBuf},
    process::{Command, Output},
    thread,
    time::{Duration, Instant},
};

use plist::{Dictionary, Value};

pub const ROLES: [&str; 2] = ["api", "worker"];

const BINARY: &str = "coding-agent-backend";
/// How long launchd waits for a run or reply to finish before killing the worker.
/// Longer would delay logging out.
const EXIT_TIMEOUT_SECS: u64 = 10;
const UNLOAD_TIMEOUT: Duration = Duration::from_secs(EXIT_TIMEOUT_SECS + 20);

pub struct Service {
    /// The agents are called `<identifier>.<role>`.
    pub identifier: String,
    pub agents_dir: PathBuf,
    pub data_dir: PathBuf,
    pub log_dir: PathBuf,
    pub env: Vec<(String, String)>,
}

#[derive(Debug, PartialEq, Clone, Copy)]
pub enum State {
    Off,
    /// launchd is about to start it again, such as after a crash.
    Waiting,
    Running,
}

impl Service {
    /// Turns it on, or updates it if it's already on.
    pub fn start(&self, binary: &Path, version: &str) -> io::Result<()> {
        fs::create_dir_all(&self.agents_dir)?;
        fs::create_dir_all(&self.log_dir)?;
        let updated = self.install(binary, version)?;
        remove_if_exists(&self.off_marker())?;
        for role in ROLES {
            if self.state(role)? != State::Off {
                if updated {
                    self.restart_role(role)?;
                }
                continue;
            }
            let path = self.plist_path(role);
            self.plist(role)
                .to_file_xml(&path)
                .map_err(io::Error::other)?;
            // launchd remembers if it was disabled, such as with launchctl
            launchctl(&["enable", &self.target(role)])?;
            launchctl(&["bootstrap", &domain(), path_str(&path)?])?;
        }
        Ok(())
    }

    /// The worker finishes its run and reply first. launchd then starts it again.
    pub fn restart(&self) -> io::Result<()> {
        ROLES.iter().try_for_each(|role| self.restart_role(role))
    }

    /// Turns it off until `start`, and removes it. Interrupts a run or reply if it
    /// takes too long to finish.
    pub fn stop(&self) -> io::Result<()> {
        fs::create_dir_all(&self.data_dir)?;
        fs::write(self.off_marker(), "")?;
        // First, so they don't start at the next login even if the rest fails
        for role in ROLES {
            remove_if_exists(&self.plist_path(role))?;
        }
        for role in ROLES {
            if self.state(role)? != State::Off {
                // It can fail while the agent is still stopping
                let result = launchctl(&["bootout", &self.target(role)]);
                if !self.wait_until_off(role)? {
                    return Err(result
                        .err()
                        .unwrap_or_else(|| io::Error::other(format!("{role} didn't stop"))));
                }
            }
        }
        match fs::remove_dir_all(self.backend_dir()) {
            Err(e) if e.kind() != io::ErrorKind::NotFound => Err(e),
            _ => Ok(()),
        }
    }

    /// Whether the user turned it off, so the app shouldn't turn it on.
    pub fn is_turned_off(&self) -> bool {
        self.off_marker().exists()
    }

    pub fn state(&self, role: &str) -> io::Result<State> {
        let output = run_launchctl(&["list", &self.label(role)])?;
        Ok(if !output.status.success() {
            State::Off
        } else if String::from_utf8_lossy(&output.stdout).contains("\"PID\" = ") {
            State::Running
        } else {
            State::Waiting
        })
    }

    fn restart_role(&self, role: &str) -> io::Result<()> {
        // Not `kickstart -k` or `bootout`, which kill it after a timeout
        match self.state(role)? {
            State::Running => launchctl(&["kill", "SIGTERM", &self.target(role)]),
            State::Waiting | State::Off => Ok(()),
        }
    }

    fn wait_until_off(&self, role: &str) -> io::Result<bool> {
        let started = Instant::now();
        while self.state(role)? != State::Off {
            if started.elapsed() > UNLOAD_TIMEOUT {
                return Ok(false);
            }
            thread::sleep(Duration::from_millis(200));
        }
        Ok(true)
    }

    /// Returns whether this replaced another version.
    fn install(&self, binary: &Path, version: &str) -> io::Result<bool> {
        let dir = self.backend_dir();
        let current = dir.join("current");
        let previous = fs::read_link(&current).ok();
        if previous.as_deref() == Some(Path::new(version)) && current.join(BINARY).exists() {
            return Ok(false);
        }

        let version_dir = dir.join(version);
        fs::create_dir_all(&version_dir)?;
        let temp_binary = version_dir.join("new");
        fs::copy(binary, &temp_binary)?;
        fs::rename(temp_binary, version_dir.join(BINARY))?;

        // Renaming a link replaces the old one in one step
        let temp_link = dir.join("new");
        remove_if_exists(&temp_link)?;
        symlink(version, &temp_link)?;
        fs::rename(temp_link, &current)?;

        // Keeps the previous one, which the worker may use until it finishes its run
        for entry in fs::read_dir(&dir)? {
            let entry = entry?;
            let name = PathBuf::from(entry.file_name());
            if entry.file_type()?.is_dir()
                && name != Path::new(version)
                && Some(&name) != previous.as_ref()
            {
                fs::remove_dir_all(entry.path())?;
            }
        }
        Ok(previous.is_some())
    }

    fn plist(&self, role: &str) -> Value {
        let text = |path: PathBuf| Value::from(path.to_string_lossy().into_owned());
        let log = self.log_dir.join(format!("{role}.log"));
        let env: Dictionary = self
            .env
            .iter()
            .map(|(name, value)| (name.clone(), Value::from(value.clone())))
            .collect();

        let mut plist = Dictionary::new();
        plist.insert("Label".into(), self.label(role).into());
        // Shows it as part of the app in System Settings > Login Items
        plist.insert(
            "AssociatedBundleIdentifiers".into(),
            self.identifier.clone().into(),
        );
        plist.insert(
            "ProgramArguments".into(),
            Value::Array(vec![
                text(self.backend_dir().join("current").join(BINARY)),
                role.into(),
                "--service".into(),
                text(log.clone()),
            ]),
        );
        plist.insert("EnvironmentVariables".into(), env.into());
        plist.insert("WorkingDirectory".into(), text(self.data_dir.clone()));
        // For errors before the backend opens its log, which is the same file
        plist.insert("StandardErrorPath".into(), text(log));
        plist.insert("RunAtLoad".into(), true.into());
        plist.insert("KeepAlive".into(), true.into());
        plist.insert("ExitTimeOut".into(), EXIT_TIMEOUT_SECS.into());
        // Otherwise, macOS can slow down the agent's commands and VMs
        plist.insert("ProcessType".into(), "Interactive".into());
        plist.into()
    }

    fn label(&self, role: &str) -> String {
        format!("{}.{role}", self.identifier)
    }

    fn target(&self, role: &str) -> String {
        format!("{}/{}", domain(), self.label(role))
    }

    fn plist_path(&self, role: &str) -> PathBuf {
        self.agents_dir.join(format!("{}.plist", self.label(role)))
    }

    fn backend_dir(&self) -> PathBuf {
        self.data_dir.join("backend")
    }

    fn off_marker(&self) -> PathBuf {
        self.data_dir.join("service-off")
    }
}

/// The logged-in user's agents.
fn domain() -> String {
    // SAFETY: getuid can't fail
    format!("gui/{}", unsafe { libc::getuid() })
}

fn run_launchctl(args: &[&str]) -> io::Result<Output> {
    Command::new("/bin/launchctl").args(args).output()
}

fn launchctl(args: &[&str]) -> io::Result<()> {
    let output = run_launchctl(args)?;
    if output.status.success() {
        return Ok(());
    }
    Err(io::Error::other(format!(
        "launchctl {} failed ({}): {}",
        args.join(" "),
        output.status,
        String::from_utf8_lossy(&output.stderr).trim()
    )))
}

fn path_str(path: &Path) -> io::Result<&str> {
    path.to_str()
        .ok_or_else(|| io::Error::other("the path isn't valid UTF-8"))
}

fn remove_if_exists(path: &Path) -> io::Result<()> {
    match fs::remove_file(path) {
        Err(e) if e.kind() != io::ErrorKind::NotFound => Err(e),
        _ => Ok(()),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn service(name: &str) -> Service {
        let dir = std::env::temp_dir().join(format!("{name}-{}", std::process::id()));
        let _ = fs::remove_dir_all(&dir);
        fs::create_dir_all(&dir).unwrap();
        Service {
            identifier: "com.coding-agent.test".into(),
            agents_dir: dir.join("agents"),
            data_dir: dir.join("data with spaces & symbols"),
            log_dir: dir.join("logs"),
            env: vec![("PATH".into(), "/bin".into())],
        }
    }

    #[test]
    fn install_switches_versions_and_keeps_the_previous_one() {
        let service = service("install");
        let binary = service.data_dir.with_file_name("binary");
        let dir = service.backend_dir();

        for (version, replaced) in [("1", false), ("1", false), ("2", true), ("3", true)] {
            fs::write(&binary, version).unwrap();
            assert_eq!(service.install(&binary, version).unwrap(), replaced);
            let installed = fs::read_to_string(dir.join("current").join(BINARY)).unwrap();
            assert_eq!(installed, version);
        }
        assert!(!dir.join("1").exists());
        assert!(dir.join("2").join(BINARY).exists());
    }

    #[test]
    fn install_repairs_a_missing_binary() {
        let service = service("repair");
        let binary = service.data_dir.with_file_name("binary");
        fs::write(&binary, "1").unwrap();
        service.install(&binary, "1").unwrap();
        fs::remove_file(service.backend_dir().join("1").join(BINARY)).unwrap();
        service.install(&binary, "1").unwrap();
        assert!(service.backend_dir().join("current").join(BINARY).exists());
    }

    #[test]
    fn plist_is_valid_and_uses_the_current_version() {
        let service = service("plist");
        let path = service.data_dir.with_file_name("test.plist");
        service.plist("api").to_file_xml(&path).unwrap();
        let lint = Command::new("/usr/bin/plutil")
            .arg("-lint")
            .arg(&path)
            .output();
        assert!(lint.unwrap().status.success());

        let plist = Value::from_file(&path).unwrap();
        let arguments = plist.as_dictionary().unwrap()["ProgramArguments"].as_array();
        let arguments: Vec<_> = arguments.unwrap().iter().map(|a| a.as_string()).collect();
        let program = service.backend_dir().join("current").join(BINARY);
        assert_eq!(arguments[0], program.to_str());
        assert_eq!(arguments[1..3], [Some("api"), Some("--service")]);
    }
}
