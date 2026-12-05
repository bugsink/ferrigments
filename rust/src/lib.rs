#![forbid(unsafe_code)]

use std::sync::Arc;

use cw_regex::{Flags, Flavor, Regex, Slots};
use pyo3::exceptions::{PyTimeoutError, PyValueError};
use pyo3::prelude::*;

pyo3::create_exception!(_ferrigements, BudgetExceeded, PyTimeoutError);

#[pyclass(module = "pygments._ferrigements")]
struct Budget {
    #[pyo3(get)]
    remaining: u64,
}

#[pymethods]
impl Budget {
    #[new]
    fn new(steps: u64) -> Self {
        Self { remaining: steps }
    }
}

#[pyclass(module = "pygments._ferrigements", frozen)]
struct Subject {
    chars: Vec<char>,
    properties: Vec<u8>,
}

#[pymethods]
impl Subject {
    #[new]
    fn new(text: &str, properties: &[u8]) -> PyResult<Self> {
        let chars: Vec<_> = text.chars().collect();
        if !properties.is_empty() && properties.len() != chars.len() {
            return Err(PyValueError::new_err(
                "character properties must match the subject length",
            ));
        }
        Ok(Self {
            chars,
            properties: properties.to_vec(),
        })
    }
}

#[pyclass(module = "pygments._ferrigements", frozen)]
struct Pattern(Arc<Regex>);

#[pymethods]
impl Pattern {
    #[new]
    fn new(pattern: &str, flags: u32) -> PyResult<Self> {
        // Only the flags used by the audited JavaScript lexer are supported.
        const MULTILINE: u32 = 8;
        const DOTALL: u32 = 16;
        if flags & !(MULTILINE | DOTALL) != 0 {
            return Err(PyValueError::new_err("unsupported regex flags"));
        }

        let flags = Flags {
            multiline: flags & MULTILINE != 0,
            dot_all: flags & DOTALL != 0,
            ..Flags::default()
        };
        Regex::new(pattern, Flavor::Python, flags)
            .map(|regex| Self(Arc::new(regex)))
            .map_err(|error| {
                PyValueError::new_err(format!(
                    "{} at pattern offset {}",
                    error.message, error.position
                ))
            })
    }
}

#[pyclass(module = "pygments._ferrigements", frozen)]
struct Rules(Vec<Arc<Regex>>);

#[pymethods]
impl Rules {
    #[new]
    fn new(patterns: Vec<PyRef<'_, Pattern>>) -> Self {
        Self(
            patterns
                .iter()
                .map(|pattern| Arc::clone(&pattern.0))
                .collect(),
        )
    }

    fn match_at(
        &self,
        subject: &Subject,
        position: usize,
        budget: &mut Budget,
    ) -> PyResult<Option<(usize, Slots)>> {
        for (index, regex) in self.0.iter().enumerate() {
            let matched = regex
                .exec_anchored_budgeted(
                    &subject.chars,
                    &subject.properties,
                    position,
                    &mut budget.remaining,
                )
                .map_err(|_| BudgetExceeded::new_err("regex step budget exhausted"))?;
            if let Some(spans) = matched {
                return Ok(Some((index, spans)));
            }
        }
        Ok(None)
    }
}

#[pymodule]
fn _ferrigements(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_class::<Budget>()?;
    module.add_class::<Pattern>()?;
    module.add_class::<Rules>()?;
    module.add_class::<Subject>()?;
    module.add("BudgetExceeded", module.py().get_type::<BudgetExceeded>())?;
    Ok(())
}
