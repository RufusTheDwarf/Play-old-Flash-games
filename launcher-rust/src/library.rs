// SPDX-License-Identifier: GPL-3.0-or-later
use crate::{catalog, storage, Result};
use serde_json::Value;
use std::collections::HashSet;
use std::fs;
use std::path::{Path, PathBuf};

pub struct Game {
    pub metadata: Value,
    pub movie: PathBuf,
}

impl Game {
    pub fn verify(&self) -> Result<()> {
        storage::verify_swf(
            &self.movie,
            self.metadata["sha256"].as_str().ok_or("Missing digest")?,
            self.metadata["size_bytes"].as_u64().ok_or("Missing size")?,
        )
    }
}

pub fn settings(root: &Path) -> Result<Value> {
    let root = storage::directory(root)?;
    let Some(path) = storage::optional_path(&root.join("settings.json"))? else {
        return Ok(serde_json::json!({}));
    };
    let data = storage::read_json(&path)?;
    if !data.is_object() {
        return Err("Settings must be an object".into());
    }
    Ok(data)
}

pub fn favorites(settings: &Value) -> HashSet<&str> {
    settings["favorites"]
        .as_array()
        .into_iter()
        .flatten()
        .filter_map(Value::as_str)
        .collect()
}

pub fn game(root: &Path, id: &str) -> Result<Game> {
    if !catalog::safe_id(id) {
        return Err("Invalid game identifier".into());
    }
    let folder = storage::directory(&root.join("games").join(id))?;
    let metadata = storage::read_json(&folder.join("game.json"))?;
    if metadata["id"] != id
        || ["title", "creator", "origin"]
            .iter()
            .any(|key| !metadata[*key].is_string())
    {
        return Err("Invalid local game metadata".into());
    }
    let sha = metadata["sha256"].as_str().ok_or("Missing digest")?;
    let size = metadata["size_bytes"].as_u64().ok_or("Missing size")?;
    if !storage::is_sha(sha) || !(8..=storage::MAX_GAME).contains(&size) {
        return Err("Invalid local game identity".into());
    }
    let filename = match metadata.get("movie") {
        None => "game.swf",
        Some(value) => {
            let name = value.as_str().ok_or("Invalid movie filename")?;
            let digest = name.strip_suffix(".swf").ok_or("Invalid movie filename")?;
            if digest != sha {
                return Err("Movie filename does not match recorded digest".into());
            }
            name
        }
    };
    let movie = storage::checked_path(&folder.join(filename))?;
    if !fs::metadata(&movie)?.is_file() {
        return Err("Missing regular movie file".into());
    }
    Ok(Game { metadata, movie })
}

pub fn load(root: &Path) -> Result<Vec<Game>> {
    let root = storage::directory(root)?;
    let Some(games) = storage::optional_path(&root.join("games"))? else {
        return Ok(Vec::new());
    };
    let mut result = Vec::new();
    for entry in fs::read_dir(games)? {
        let entry = entry?;
        let id = entry
            .file_name()
            .into_string()
            .map_err(|_| "Non-UTF-8 game ID")?;
        if catalog::safe_id(&id)
            && storage::optional_path(&entry.path().join("game.json"))?.is_some()
        {
            result.push(game(&root, &id)?);
        }
    }
    Ok(result)
}

pub fn field<'a>(value: &'a Value, key: &str) -> &'a str {
    value[key].as_str().unwrap_or("")
}

pub fn matches_query(value: &Value, query: &str) -> bool {
    let haystack = format!("{} {}", field(value, "title"), field(value, "creator")).to_lowercase();
    query
        .to_lowercase()
        .split_whitespace()
        .all(|term| haystack.contains(term))
}

pub fn sort_rows(rows: &mut [&Value], key: &str) -> Result<()> {
    if !["title", "creator", "category"].contains(&key) {
        return Err("Sort must be title, creator or category".into());
    }
    rows.sort_by_cached_key(|row| {
        (
            field(row, key).is_empty(),
            field(row, key).to_lowercase(),
            field(row, "title").to_lowercase(),
            field(row, "id").to_owned(),
        )
    });
    Ok(())
}

pub fn select<'a>(
    rows: impl Iterator<Item = &'a Value>,
    query: &str,
    sort: &str,
    category: &str,
) -> Result<Vec<&'a Value>> {
    let mut visible: Vec<_> = rows
        .filter(|row| matches_query(row, query))
        .filter(|row| {
            category.is_empty()
                || row["category"] == category
                || row["categories"]
                    .as_array()
                    .is_some_and(|items| items.iter().any(|item| item == category))
        })
        .collect();
    sort_rows(&mut visible, sort)?;
    Ok(visible)
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn profile_read_only_and_integrity() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let folder = dir.path().join("games/test");
        fs::create_dir_all(&folder)?;
        let movie = folder.join("game.swf");
        fs::write(&movie, b"FWS\x08\x0c\x00\x00\x00test")?;
        let (sha, size) = storage::sha256(&movie, storage::MAX_GAME)?;
        let mut meta = json!({"id":"test","title":"Example","creator":"Author","origin":"local","sha256":sha,"size_bytes":size});
        fs::write(folder.join("game.json"), serde_json::to_vec(&meta)?)?;
        let raw = br#"{"favorites":["test"],"future_setting":42}"#;
        fs::write(dir.path().join("settings.json"), raw)?;
        let settings = settings(dir.path())?;
        assert!(favorites(&settings).contains("test"));
        assert_eq!(settings["future_setting"], 42);
        assert_eq!(fs::read(dir.path().join("settings.json"))?, raw);
        let games = load(dir.path())?;
        assert_eq!(games.len(), 1);
        games[0].verify()?;
        fs::write(&movie, b"FWS\x08\x0c\x00\x00\x00fail")?;
        assert!(games[0].verify().is_err());
        meta["movie"] = json!("../escape.swf");
        fs::write(folder.join("game.json"), serde_json::to_vec(&meta)?)?;
        assert!(game(dir.path(), "test").is_err());
        Ok(())
    }

    #[test]
    fn search_sort_and_category() -> Result<()> {
        let rows = [
            json!({"id":"b","title":"Beta","creator":"Author","category":"Puzzle"}),
            json!({"id":"a","title":"Alpha","creator":"Author","categories":["Puzzle"]}),
        ];
        let found = select(rows.iter(), "AUTHOR", "title", "Puzzle")?;
        assert_eq!(found[0]["id"], "a");
        assert_eq!(found.len(), 2);
        assert!(select(rows.iter(), "missing", "title", "")?.is_empty());
        Ok(())
    }
}
