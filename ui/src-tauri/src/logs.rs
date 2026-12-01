use std::{
    fs::{self, File},
    io::{self, BufRead, BufReader, Write},
    path::Path,
    thread,
    time::Duration,
};

const POLL_INTERVAL: Duration = Duration::from_millis(200);

pub fn create(dir: &Path, role: &str) -> io::Result<File> {
    let path = dir.join(format!("{role}.log"));
    if path.exists() {
        fs::rename(&path, dir.join(format!("{role}.old.log")))?;
    }
    let log = File::create(&path)?;
    if tauri::is_dev() {
        let reader = File::open(path)?;
        let prefix = format!("[{role}] ");
        thread::spawn(move || copy_to_stdout(reader, &prefix));
    }
    Ok(log)
}

fn copy_to_stdout(log: File, prefix: &str) -> io::Result<()> {
    let mut reader = BufReader::new(log);
    let mut line = Vec::new();
    loop {
        reader.read_until(b'\n', &mut line)?;
        // At the end of the file, the line may be only partly written
        if !line.ends_with(b"\n") {
            thread::sleep(POLL_INTERVAL);
            continue;
        }
        let mut stdout = io::stdout().lock();
        stdout.write_all(prefix.as_bytes())?;
        stdout.write_all(&line)?;
        stdout.flush()?;
        line.clear();
    }
}
