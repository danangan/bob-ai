//! Lets the UI control the background service. In development, and on other systems,
//! the backend runs with the app instead (see backend.rs).

use std::{env, error::Error, fs, io, sync::Mutex};

use serde::Serialize;
use tauri::{App, AppHandle, Manager, State as TauriState};

use crate::{
    backend,
    service::{Service, State, ROLES},
};

/// Set by build.rs. Empty if the backend hasn't been packaged.
const VERSION: &str = env!("BACKEND_VERSION");

pub struct Background {
    service: Service,
    /// Held while the service is being changed.
    changing: Mutex<()>,
    /// Why the last change failed.
    error: Mutex<Option<String>>,
}

#[derive(Serialize)]
pub struct Status {
    /// The backend's version must be the same.
    version: &'static str,
    on: bool,
    running: bool,
    changing: bool,
    error: Option<String>,
}

impl Background {
    fn change(&self, change: impl FnOnce(&Service) -> io::Result<()>) -> Result<(), String> {
        let _guard = self.changing.lock().unwrap();
        let result = change(&self.service).map_err(|e| e.to_string());
        *self.error.lock().unwrap() = result.clone().err();
        result
    }
}

fn start(service: &Service) -> io::Result<()> {
    if VERSION.is_empty() {
        return Err(io::Error::other("the app was built without the backend"));
    }
    service.start(&backend::sidecar_path()?, VERSION)
}

/// Turns on or updates the service, unless the user turned it off.
pub fn setup(app: &App) -> Result<(), Box<dyn Error>> {
    if !cfg!(target_os = "macos") {
        return backend::start(app);
    }

    let service = create_service(app)?;
    if tauri::is_dev() {
        for role in ROLES {
            if service.state(role)? != State::Off {
                return Err(
                    "the installed app's background service is on, and uses the same \
                    port and database. Turn it off in that app's Settings first."
                        .into(),
                );
            }
        }
        return backend::start(app);
    }

    let turned_off = service.is_turned_off();
    app.manage(Background {
        service,
        changing: Mutex::new(()),
        error: Mutex::new(None),
    });
    if !turned_off {
        let app = app.handle().clone();
        // Copying the backend would delay showing the window
        std::thread::spawn(move || {
            if let Err(e) = app.state::<Background>().change(start) {
                eprintln!("could not start the background service: {e}");
            }
        });
    }
    Ok(())
}

fn create_service(app: &App) -> Result<Service, Box<dyn Error>> {
    let path = app.path();
    let env_file = match env::var("CODING_AGENT_ENV_FILE") {
        Ok(file) => file,
        Err(_) => path.app_config_dir()?.join(".env").display().to_string(),
    };
    let env = [
        ("CODING_AGENT_ENV_FILE", env_file),
        ("HOST", "127.0.0.1".into()),
        ("PORT", "8000".into()),
        (
            "PATH",
            backend::search_path("/usr/bin:/bin:/usr/sbin:/sbin"),
        ),
        ("PYTHONUNBUFFERED", "1".into()),
    ];
    Ok(Service {
        identifier: app.config().identifier.clone(),
        agents_dir: path.home_dir()?.join("Library/LaunchAgents"),
        data_dir: path.app_data_dir()?,
        log_dir: path.app_log_dir()?,
        env: env.map(|(name, value)| (name.into(), value)).into(),
    })
}

/// Changes if the file is deleted, so don't keep it after it's rejected.
#[tauri::command(async)]
pub fn api_token(app: AppHandle) -> Result<String, String> {
    let home = app.path().home_dir().map_err(|e| e.to_string())?;
    // Must match backend/src/coding_agent/core/api_token.py
    let path = home.join(".coding-agent/api-token");
    let token = fs::read_to_string(&path)
        .map_err(|e| format!("could not read the API token from {}: {e}", path.display()))?;
    Ok(token.trim().into())
}

/// Returns nothing if the backend runs with the app.
#[tauri::command(async)]
pub fn service_status(app: AppHandle) -> Result<Option<Status>, String> {
    let Some(background) = app.try_state::<Background>() else {
        return Ok(None);
    };
    let states = ROLES
        .iter()
        .map(|role| background.service.state(role))
        .collect::<io::Result<Vec<_>>>()
        .map_err(|e| e.to_string())?;
    let status = Status {
        version: VERSION,
        on: states.iter().all(|state| *state != State::Off),
        running: states.iter().all(|state| *state == State::Running),
        changing: background.changing.try_lock().is_err(),
        error: background.error.lock().unwrap().clone(),
    };
    Ok(Some(status))
}

#[tauri::command(async)]
pub fn start_service(background: TauriState<'_, Background>) -> Result<(), String> {
    background.change(start)
}

#[tauri::command(async)]
pub fn restart_service(background: TauriState<'_, Background>) -> Result<(), String> {
    background.change(Service::restart)
}

#[tauri::command(async)]
pub fn stop_service(background: TauriState<'_, Background>) -> Result<(), String> {
    background.change(Service::stop)
}
