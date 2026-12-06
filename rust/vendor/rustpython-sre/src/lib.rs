#![forbid(unsafe_code)]

mod constants;
mod engine;
mod scratch;
mod string;

pub use constants::{SreAtCode, SreCatCode, SreOpcode};
pub use engine::{Request, State};
pub use scratch::ScratchBudget;
pub use string::{Subject, UnicodeProperties};

use string::StringCursor;

const MAXREPEAT: usize = u32::MAX as usize;
