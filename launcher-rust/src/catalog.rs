// SPDX-License-Identifier: GPL-3.0-or-later
use crate::{storage, Result};
use percent_encoding::percent_decode_str;
use regex::Regex;
use serde_json::Value;
use std::collections::{HashMap, HashSet};
use std::path::Path;
use std::sync::LazyLock;
use url::Url;

const SCHEMA: &str = include_str!("../../catalog/games.schema.json");
const RELEASE_PREFIX: &str =
    "https://github.com/RufusTheDwarf/Play-old-Flash-games/releases/download/";
static ID: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"^[a-z0-9]+(?:-[a-z0-9]+)*\z").expect("static regex"));
static TAG: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"^catalog-[0-9]+\.[0-9]+\.[0-9]+\z").expect("static regex"));

pub fn safe_filename(name: &str) -> bool {
    let stem = name
        .split('.')
        .next()
        .unwrap_or("")
        .trim_end()
        .to_ascii_uppercase();
    let numbered_device = ["COM", "LPT"].iter().any(|prefix| {
        stem.strip_prefix(*prefix).is_some_and(|suffix| {
            matches!(
                suffix,
                "1" | "2" | "3" | "4" | "5" | "6" | "7" | "8" | "9" | "¹" | "²" | "³"
            )
        })
    });
    !name.is_empty()
        && name.chars().count() <= 200
        && name != "."
        && name != ".."
        && !name.ends_with([' ', '.'])
        && !matches!(
            stem.as_str(),
            "CON" | "PRN" | "AUX" | "NUL" | "CONIN$" | "CONOUT$"
        )
        && !numbered_device
        && !name
            .chars()
            .any(|c| c.is_control() || "<>:\"/\\|?*".contains(c))
}

pub fn safe_id(value: &str) -> bool {
    value.len() <= 100 && ID.is_match(value) && safe_filename(value)
}

fn checked_url(value: &str) -> Result<Url> {
    if !value.starts_with("https://")
        || !value.is_ascii()
        || value.bytes().any(|b| b <= 32 || b == 127 || b == b'\\')
    {
        return Err("Invalid HTTPS URL".into());
    }
    let authority = value[8..].split(['/', '?', '#']).next().unwrap_or("");
    let url = Url::parse(value)?;
    if authority.is_empty()
        || authority.contains('@')
        || url.host_str().is_none()
        || url.port().is_some()
        || url.fragment().is_some()
    {
        return Err("Untrusted HTTPS URL".into());
    }
    Ok(url)
}

fn swf_name(name: &str) -> Result<()> {
    let decoded = percent_decode_str(name).decode_utf8()?;
    if !safe_filename(&decoded) || !decoded.to_ascii_lowercase().ends_with(".swf") {
        return Err("Invalid SWF filename".into());
    }
    Ok(())
}

fn payload(value: &Value) -> Result<()> {
    let raw = value["download_url"]
        .as_str()
        .ok_or("Missing download URL")?;
    let url = checked_url(raw)?;
    let size = value["size_bytes"].as_u64().ok_or("Invalid game size")?;
    if !(1..=storage::MAX_GAME).contains(&size) {
        return Err("Game exceeds size limit".into());
    }
    if value["distribution"] == "github_release" {
        let tail = raw
            .strip_prefix(RELEASE_PREFIX)
            .ok_or("Wrong release repository")?;
        let (tag, name) = tail.split_once('/').ok_or("Missing release filename")?;
        if !TAG.is_match(tag) || url.query().is_some() || name.contains('/') {
            return Err("Invalid versioned release path".into());
        }
        swf_name(name)?;
    } else {
        if value.get("asset_id").is_some() {
            return Err("External payload cannot carry a GitHub asset ID".into());
        }
        swf_name(url.path().rsplit('/').next().unwrap_or(""))?;
    }
    Ok(())
}

pub fn validate(data: &Value) -> Result<()> {
    let schema = serde_json::from_str(SCHEMA)?;
    let validator = jsonschema::validator_for(&schema)?;
    validator.validate(data).map_err(|err| err.to_string())?;
    let mut ids = HashSet::new();
    let mut hashes = HashMap::new();
    let mut urls = HashSet::new();
    for game in data["games"].as_array().ok_or("Missing games")? {
        let id = game["id"].as_str().ok_or("Missing game ID")?;
        if !safe_id(id) || id.strip_prefix("local-").is_some_and(storage::is_sha) || !ids.insert(id)
        {
            return Err(format!("Invalid, reserved or duplicate ID: {id}").into());
        }
        checked_url(game["source_url"].as_str().ok_or("Missing source URL")?)?;
        if let Some(url) = game["preservation"]["archive_url"].as_str() {
            checked_url(url)?;
        }
        let media = game["media"].as_array().into_iter().flatten();
        for image in game
            .get("thumbnail")
            .into_iter()
            .chain(game.get("screenshot"))
            .chain(media)
        {
            let url = checked_url(image["url"].as_str().ok_or("Missing image URL")?)?;
            let path = url.path().to_ascii_lowercase();
            if ![".png", ".jpg", ".jpeg"]
                .iter()
                .any(|ext| path.ends_with(*ext))
            {
                return Err("Invalid image URL".into());
            }
        }
        let revisions = game["revisions"].as_array().into_iter().flatten();
        for item in std::iter::once(game).chain(revisions) {
            payload(item)?;
            let sha = item["sha256"].as_str().ok_or("Missing digest")?;
            let url = item["download_url"].as_str().ok_or("Missing URL")?;
            if *hashes.entry(sha).or_insert(id) != id || !urls.insert(url) {
                return Err("Duplicate payload identity".into());
            }
        }
    }
    Ok(())
}

pub fn load(path: &Path) -> Result<Value> {
    let data = storage::read_json(path)?;
    validate(&data)?;
    Ok(data)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn existing_catalog_and_invalid_payloads() -> Result<()> {
        let original: Value = serde_json::from_str(include_str!("../../catalog/games.json"))?;
        validate(&original)?;
        for url in [
            "http://github.com/file.swf",
            "https://user@github.com/file.swf",
            "https://github.com/RufusTheDwarf/Play-old-Flash-games/releases/download/latest/a.swf",
            "https://github.com/RufusTheDwarf/Play-old-Flash-games/releases/download/catalog-1.0.0/%2e%2e%2fa.swf",
        ] {
            let mut bad = original.clone();
            bad["games"][0]["download_url"] = Value::from(url);
            assert!(validate(&bad).is_err());
        }
        let mut bad = original.clone();
        bad["games"][0]["rights"]["status"] = Value::from("unverified");
        assert!(validate(&bad).is_err());
        Ok(())
    }

    #[test]
    fn windows_names() {
        for name in ["..", "CON", "COM1.txt", "LPT².swf", "a/b", "a\\b", "a."] {
            assert!(!safe_filename(name));
        }
        assert!(safe_filename("orbit-scout.swf"));
    }
}
