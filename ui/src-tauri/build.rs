use std::{fs, path::Path};

// Created by scripts/build-sidecar.sh
const VERSION_FILE: &str = "binaries/VERSION";

fn main() {
    // Cargo would always rebuild if this were missing, such as in development
    if Path::new(VERSION_FILE).exists() {
        println!("cargo:rerun-if-changed={VERSION_FILE}");
    }
    let version = fs::read_to_string(VERSION_FILE).unwrap_or_default();
    println!("cargo:rustc-env=BACKEND_VERSION={}", version.trim());
    tauri_build::build()
}
