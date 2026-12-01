//! Runs the API and worker with the app, instead of as a service.

use std::{
    env,
    error::Error,
    fs::{self, File},
    io,
    path::{Path, PathBuf},
    process::{Command, ExitStatus, Stdio},
    sync::Mutex,
    thread,
    time::Duration,
};

use tauri::{App, Manager};

use crate::logs;

const RESTART_DELAY: Duration = Duration::from_secs(5);

// On macOS, a process spawned while another's pipe is being created can inherit that
// pipe, which would keep it open after the app exits
static SPAWN_LOCK: Mutex<()> = Mutex::new(());

pub fn start(app: &App) -> Result<(), Box<dyn Error>> {
    let config_dir = app.path().app_config_dir()?;
    let log_dir = app.path().app_log_dir()?;
    fs::create_dir_all(&config_dir)?;
    fs::create_dir_all(&log_dir)?;

    for role in ["api", "worker"] {
        let log = logs::create(&log_dir, role)?;
        let config_dir = config_dir.clone();
        thread::spawn(move || loop {
            match run(role, &config_dir, &log) {
                Ok(status) => eprintln!("{role} stopped ({status}), restarting"),
                Err(e) => eprintln!("could not run {role}: {e}"),
            }
            thread::sleep(RESTART_DELAY);
        });
    }
    Ok(())
}

/// Runs until the process exits. It stops itself when the app exits, because that
/// closes its stdin. Killing it wouldn't stop PyInstaller's child process and would
/// interrupt a running task.
fn run(role: &str, config_dir: &Path, log: &File) -> io::Result<ExitStatus> {
    let mut command = command(config_dir)?;
    command
        .arg(role)
        .env("HOST", "127.0.0.1")
        .env("PORT", "8000")
        .env("PYTHONUNBUFFERED", "1")
        .stdin(Stdio::piped())
        // Log to a file, since the worker can outlive the app to finish its task
        .stdout(log.try_clone()?)
        .stderr(log.try_clone()?);

    let mut child = {
        let _guard = SPAWN_LOCK.lock().unwrap();
        command.spawn()?
    };
    // wait() would close stdin if it were still in `child`
    let _stdin = child.stdin.take();
    child.wait()
}

fn command(config_dir: &Path) -> io::Result<Command> {
    if tauri::is_dev() {
        let mut command = Command::new("uv");
        command
            .args(["run", "python", "-m", "coding_agent.sidecar"])
            .current_dir(concat!(env!("CARGO_MANIFEST_DIR"), "/../../backend"));
        return Ok(command);
    }

    let mut command = Command::new(sidecar_path()?);
    let path = env::var("PATH").unwrap_or_default();
    command
        .current_dir(config_dir)
        .env("PATH", search_path(&path));
    if env::var_os("CODING_AGENT_ENV_FILE").is_none() {
        command.env("CODING_AGENT_ENV_FILE", config_dir.join(".env"));
    }
    Ok(command)
}

pub fn sidecar_path() -> io::Result<PathBuf> {
    let name = format!("coding-agent-backend{}", env::consts::EXE_SUFFIX);
    Ok(tauri::utils::platform::current_exe()?.with_file_name(name))
}

/// Apps opened from Finder, and services, don't get the shell's PATH, which is needed
/// to find limactl.
pub fn search_path(path: &str) -> String {
    format!("{path}:/opt/homebrew/bin:/usr/local/bin")
}
