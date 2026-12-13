// SPDX-License-Identifier: GPL-3.0-or-later
use crate::Result;
use serde_json::Value;
use sha2::{Digest, Sha256};
use std::fs::{self, File, Metadata};
use std::io::{Read, Seek};
use std::path::{Path, PathBuf};

pub const MAX_JSON: u64 = 16 * 1024 * 1024;
pub const MAX_GAME: u64 = 128 * 1024 * 1024;
pub const MAX_ENGINE: u64 = 512 * 1024 * 1024;

fn is_link(meta: &Metadata) -> bool {
    #[cfg(windows)]
    {
        use std::os::windows::fs::MetadataExt;
        meta.file_attributes() & 0x400 != 0 || meta.file_type().is_symlink()
    }
    #[cfg(not(windows))]
    {
        meta.file_type().is_symlink()
    }
}

pub fn checked_path(path: &Path) -> Result<PathBuf> {
    let path = std::path::absolute(path)?;
    // Explicit user-selected paths may contain parent components. Metadata
    // identifiers and movie names are validated before they become paths.
    for ancestor in path.ancestors() {
        if is_link(&fs::symlink_metadata(ancestor)?) {
            return Err("Symbolic link or reparse point is not accepted".into());
        }
    }
    Ok(path)
}

pub fn optional_path(path: &Path) -> Result<Option<PathBuf>> {
    match fs::symlink_metadata(path) {
        Ok(_) => Ok(Some(checked_path(path)?)),
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => Ok(None),
        Err(error) => Err(error.into()),
    }
}

pub fn directory(path: &Path) -> Result<PathBuf> {
    let path = checked_path(path)?;
    if !fs::metadata(&path)?.is_dir() {
        return Err("Expected directory".into());
    }
    Ok(path)
}

fn regular(path: &Path) -> Result<File> {
    let path = checked_path(path)?;
    if !fs::metadata(&path)?.is_file() {
        return Err("Expected regular file".into());
    }
    let file = File::open(path)?;
    if !file.metadata()?.is_file() {
        return Err("Expected regular file".into());
    }
    Ok(file)
}

pub fn read_bytes(path: &Path, limit: u64) -> Result<Vec<u8>> {
    let mut bytes = Vec::new();
    regular(path)?.take(limit + 1).read_to_end(&mut bytes)?;
    if bytes.len() as u64 > limit {
        return Err("File exceeds read limit".into());
    }
    Ok(bytes)
}

pub fn read_json(path: &Path) -> Result<Value> {
    Ok(serde_json::from_slice(&read_bytes(path, MAX_JSON)?)?)
}

pub fn is_sha(value: &str) -> bool {
    value.len() == 64
        && value
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}

pub fn sha256(path: &Path, limit: u64) -> Result<(String, u64)> {
    let mut file = regular(path)?;
    hash_reader(&mut file, limit)
}

fn hash_reader(file: &mut File, limit: u64) -> Result<(String, u64)> {
    let mut hash = Sha256::new();
    let mut reader = file.take(limit + 1);
    let mut buffer = [0; 64 * 1024];
    let mut count = 0;
    loop {
        let n = reader.read(&mut buffer)?;
        if n == 0 {
            break;
        }
        count += n as u64;
        if count > limit {
            return Err("File exceeds hash limit".into());
        }
        hash.update(&buffer[..n]);
    }
    Ok((format!("{:x}", hash.finalize()), count))
}

pub fn verify_swf(path: &Path, expected: &str, size: u64) -> Result<()> {
    if !is_sha(expected) || !(8..=MAX_GAME).contains(&size) {
        return Err("Invalid expected SWF identity".into());
    }
    let mut file = regular(path)?;
    let mut header = [0; 8];
    file.read_exact(&mut header)?;
    let expanded = u32::from_le_bytes([header[4], header[5], header[6], header[7]]) as u64;
    if !matches!(&header[..3], b"FWS" | b"CWS" | b"ZWS")
        || !(8..=512 * 1024 * 1024).contains(&expanded)
        || (&header[..3] == b"FWS" && expanded != size)
    {
        return Err("Invalid SWF header".into());
    }
    file.rewind()?;
    let (actual, length) = hash_reader(&mut file, MAX_GAME)?;
    if actual != expected || length != size {
        return Err("SWF size or checksum mismatch".into());
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn known_sha_and_limit() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let path = dir.path().join("file");
        fs::write(&path, b"abc")?;
        assert_eq!(
            sha256(&path, 3)?,
            (
                "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad".into(),
                3
            )
        );
        assert!(sha256(&path, 2).is_err());
        fs::create_dir(dir.path().join("sub"))?;
        let relative = dir.path().join("sub/../file");
        assert_eq!(sha256(&relative, 3)?, sha256(&path, 3)?);
        Ok(())
    }

    #[cfg(unix)]
    #[test]
    fn rejects_link() -> Result<()> {
        let dir = tempfile::tempdir()?;
        let path = dir.path().join("file");
        fs::write(&path, b"abc")?;
        let link = dir.path().join("link");
        std::os::unix::fs::symlink(path, &link)?;
        assert!(read_bytes(&link, 8).is_err());
        Ok(())
    }
}
