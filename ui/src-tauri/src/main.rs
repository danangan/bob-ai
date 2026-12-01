// Prevents a console window from opening in Windows release builds
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod backend;
mod background;
mod logs;
mod service;

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_http::init())
        // Also opens target="_blank" links in the default browser
        .plugin(tauri_plugin_opener::init())
        .invoke_handler(tauri::generate_handler![
            background::api_token,
            background::service_status,
            background::start_service,
            background::restart_service,
            background::stop_service,
        ])
        .setup(|app| background::setup(app))
        .run(tauri::generate_context!())
        .expect("failed to run the app");
}
