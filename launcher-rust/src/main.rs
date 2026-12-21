// SPDX-License-Identifier: GPL-3.0-or-later
#![forbid(unsafe_code)]
use flasharchive_preview::{catalog, library, runtime, storage, Result};
use serde_json::{json, Value};
use std::hint::black_box;
use std::path::Path;
use std::time::Instant;

const HELP: &str = "Flash Archive / Rust preview
  catalog <catalog.json> [query] [title|creator|category] [category]
  library <profile> [query] [title|creator|category] [category] [all|favorites]
  settings <profile>
  verify <profile> <id>
  engine <profile> [engine-folder]
  plan <profile> <id> [engine-folder]
  bench <catalog.json> <file> <iterations> [query]

Read-only inspection. No downloads, updates or playback.";

fn elapsed<T>(count: u32, mut action: impl FnMut() -> Result<T>) -> Result<f64> {
    let start = Instant::now();
    for _ in 0..count {
        black_box(action()?);
    }
    Ok(start.elapsed().as_secs_f64() * 1000.0 / f64::from(count))
}

fn bench(catalog_path: &Path, file: &Path, count: u32, query: &str) -> Result<Value> {
    if !(1..=1000).contains(&count) {
        return Err("Iterations must be 1 through 1000".into());
    }
    let bytes = storage::read_bytes(catalog_path, storage::MAX_JSON)?;
    let data: Value = serde_json::from_slice(&bytes)?;
    let rows = data["games"].as_array().ok_or("Missing games")?;
    let (sha, size) = storage::sha256(file, storage::MAX_GAME)?;
    let parse = elapsed(count, || Ok(serde_json::from_slice::<Value>(&bytes)?))?;
    let search = elapsed(count, || {
        Ok(rows
            .iter()
            .filter(|row| library::matches_query(row, query))
            .count())
    })?;
    let sort = elapsed(count, || {
        let mut copy: Vec<_> = rows.iter().collect();
        library::sort_rows(&mut copy, "title")?;
        Ok(copy)
    })?;
    let hash = elapsed(count, || storage::sha256(file, storage::MAX_GAME))?;
    Ok(
        json!({"iterations":count,"rows":rows.len(),"matches":rows.iter().filter(|row| library::matches_query(row, query)).count(),"sha256":sha,"bytes":size,"parse_ms":parse,"search_ms":search,"sort_ms":sort,"sha256_ms":hash}),
    )
}

fn run(args: &[String]) -> Result<Value> {
    let command = args.first().map(String::as_str).unwrap_or("");
    let get = |index: usize| args.get(index).map(String::as_str).unwrap_or("");
    let path = |index: usize| Path::new(get(index));
    match command {
        "catalog" if (2..=5).contains(&args.len()) => {
            let data = catalog::load(path(1))?;
            let sort = args.get(3).map_or("title", String::as_str);
            let rows = library::select(
                data["games"].as_array().ok_or("Missing games")?.iter(),
                get(2),
                sort,
                get(4),
            )?;
            Ok(
                json!({"catalog_version":data["catalog_version"],"download_eligibility_checked":false,"games":rows}),
            )
        }
        "library" if (2..=6).contains(&args.len()) => {
            let games = library::load(path(1))?;
            let settings = library::settings(path(1))?;
            let favorites = library::favorites(&settings);
            let filter = args.get(5).map_or("all", String::as_str);
            if !["all", "favorites"].contains(&filter) {
                return Err("Filter must be all or favorites".into());
            }
            let rows = games
                .iter()
                .map(|game| &game.metadata)
                .filter(|row| filter == "all" || favorites.contains(library::field(row, "id")));
            let sort = args.get(3).map_or("title", String::as_str);
            let rows = library::select(rows, get(2), sort, get(4))?;
            Ok(json!({"integrity_checked":false,"games":rows}))
        }
        "settings" if args.len() == 2 => library::settings(path(1)),
        "verify" if args.len() == 3 => {
            library::game(path(1), get(2))?.verify()?;
            Ok(json!({"id":get(2),"verified":true}))
        }
        "engine" if (2..=3).contains(&args.len()) => {
            let folder = if args.len() == 3 {
                path(2).to_path_buf()
            } else {
                runtime::active_folder(path(1))?
            };
            runtime::inspect(&folder)
        }
        "plan" if (3..=4).contains(&args.len()) => {
            let folder = if args.len() == 4 {
                path(3).to_path_buf()
            } else {
                runtime::active_folder(path(1))?
            };
            runtime::plan(path(1), get(2), &folder)
        }
        "bench" if (4..=5).contains(&args.len()) => {
            bench(path(1), path(2), get(3).parse()?, get(4))
        }
        _ => Err(HELP.into()),
    }
}

fn main() -> std::process::ExitCode {
    let args: std::result::Result<Vec<_>, _> = std::env::args_os()
        .skip(1)
        .map(|arg| arg.into_string())
        .collect();
    let Ok(args) = args else {
        eprintln!("Arguments must be valid UTF-8");
        return std::process::ExitCode::FAILURE;
    };
    if args.is_empty() || args == ["--help"] || args == ["-h"] {
        println!("{HELP}");
        return std::process::ExitCode::SUCCESS;
    }
    match run(&args).and_then(|output| Ok(serde_json::to_string_pretty(&output)?)) {
        Ok(output) => {
            println!("{output}");
            std::process::ExitCode::SUCCESS
        }
        Err(error) => {
            eprintln!("Flash Archive: {error:?}");
            std::process::ExitCode::FAILURE
        }
    }
}
