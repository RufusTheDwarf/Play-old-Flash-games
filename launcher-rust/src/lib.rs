// SPDX-License-Identifier: GPL-3.0-or-later
#![forbid(unsafe_code)]

pub mod catalog;
pub mod library;
pub mod runtime;
pub mod storage;

pub type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
