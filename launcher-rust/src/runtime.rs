// SPDX-License-Identifier: GPL-3.0-or-later
use crate::{library, storage, Result};
use regex::Regex;
use serde_json::{json, Value};
use std::path::{Path, PathBuf};
use std::sync::LazyLock;

static ENGINE_DIR: LazyLock<Regex> = LazyLock::new(|| {
    Regex::new(
        r"^v[0-9]+\.[0-9]+\.[0-9]+(?:-(?:alpha|beta|rc)\.?\d+)?-[a-f0-9]{12,64}(?:-[a-f0-9]{8})?\z",
    )
    .expect("static regex")
});

fn executable_name() -> Result<&'static str> {
    match std::env::consts::OS {
        "windows" => Ok("ruffle.exe"),
        "linux" => Ok("ruffle"),
        _ => Err("Unsupported desktop platform".into()),
    }
}

pub fn active_folder(root: &Path) -> Result<PathBuf> {
    let root = storage::directory(root)?;
    let runtime = root.join("runtime/ruffle");
    let current = storage::optional_path(&runtime.join("active-version.json"))?;
    let (pointer, parent) = if let Some(path) = current {
        let data = storage::read_json(&path)?;
        let parent = if data["legacy"] == true {
            root.join("engines")
        } else {
            runtime.join("versions")
        };
        (data, parent)
    } else {
        (
            storage::read_json(&root.join("engines/active.json"))?,
            root.join("engines"),
        )
    };
    let name = pointer["directory"]
        .as_str()
        .ok_or("Missing engine directory")?;
    if !ENGINE_DIR.is_match(name) {
        return Err("No supported active engine; specify an explicit bundled engine folder".into());
    }
    storage::directory(&parent.join(name))
}

pub fn inspect(folder: &Path) -> Result<Value> {
    let folder = storage::directory(folder)?;
    let metadata = storage::read_json(&folder.join("engine.json"))?;
    if metadata["tag"] != "v0.8.0" {
        return Err("Only the v0.8.0 argument contract is supported by this preview".into());
    }
    let expected = metadata["exe_sha256"]
        .as_str()
        .ok_or("Missing executable digest")?;
    if !storage::is_sha(expected) {
        return Err("Invalid engine digest".into());
    }
    let executable = storage::checked_path(&folder.join(executable_name()?))?;
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        if executable.metadata()?.permissions().mode() & 0o111 == 0 {
            return Err("Engine is not marked executable".into());
        }
    }
    let (actual, size) = storage::sha256(&executable, storage::MAX_ENGINE)?;
    if actual != expected || size == 0 {
        return Err("Engine executable checksum mismatch".into());
    }
    Ok(
        json!({"program":executable,"tag":"v0.8.0","sha256":actual,"cwd":folder,"provenance_verified":false}),
    )
}

pub fn plan(root: &Path, id: &str, folder: &Path) -> Result<Value> {
    let root = storage::directory(root)?;
    let game = library::game(&root, id)?;
    game.verify()?;
    let engine = inspect(folder)?;
    let saves = root.join("saves");
    let config = root.join("ruffle-config");
    let cache = root.join("ruffle-cache");
    for path in [&saves, &config, &cache] {
        if let Some(existing) = storage::optional_path(path)? {
            storage::directory(&existing)?;
        }
    }
    Ok(json!({
        "program":engine["program"],
        "cwd":engine["cwd"],
        "args":[
            "--open-url-mode","deny",
            "--filesystem-access-mode","deny",
            "--tcp-connections","deny",
            "--save-directory",saves,
            "--config",config,
            "--cache-directory",cache,
            game.movie
        ],
        "executed":false,
        "provenance_verified":false
    }))
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;

    #[test]
    fn engine_and_dry_run() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let engine = dir.path().join("engine");
        fs::create_dir(&engine)?;
        let executable = engine.join(executable_name()?);
        fs::write(&executable, b"fixture, never executed")?;
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            fs::set_permissions(&executable, fs::Permissions::from_mode(0o700))?;
        }
        let (sha, _) = storage::sha256(&executable, storage::MAX_ENGINE)?;
        fs::write(
            engine.join("engine.json"),
            serde_json::to_vec(&json!({"tag":"v0.8.0","exe_sha256":sha}))?,
        )?;
        let game = dir.path().join("games/test");
        fs::create_dir_all(&game)?;
        let movie = game.join("game.swf");
        fs::write(&movie, b"FWS\x08\x0c\x00\x00\x00test")?;
        let (sha, size) = storage::sha256(&movie, storage::MAX_GAME)?;
        fs::write(
            game.join("game.json"),
            serde_json::to_vec(
                &json!({"id":"test","title":"Test","creator":"Test","origin":"local","sha256":sha,"size_bytes":size}),
            )?,
        )?;
        let plan = plan(dir.path(), "test", &engine)?;
        assert_eq!(plan["executed"], false);
        assert_eq!(plan["args"][1], "deny");
        assert_eq!(plan["args"][3], "deny");
        assert_eq!(plan["args"][5], "deny");
        assert!(!dir.path().join("saves").exists());
        fs::write(&executable, b"tampered")?;
        assert!(inspect(&engine).is_err());
        Ok(())
    }
}
