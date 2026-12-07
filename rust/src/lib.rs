#![forbid(unsafe_code)]

mod sre;

use pyo3::exceptions::PyTimeoutError;
use pyo3::prelude::*;

pyo3::create_exception!(_ferrigments, BudgetExceeded, PyTimeoutError);

#[pyclass(module = "ferrigments._ferrigments")]
struct Budget {
    #[pyo3(get)]
    remaining: u64,
    max_match_bytes: usize,
}

#[pymethods]
impl Budget {
    #[new]
    #[pyo3(signature = (steps, max_match_bytes = 4 * 1024 * 1024))]
    fn new(steps: u64, max_match_bytes: usize) -> Self {
        Self {
            remaining: steps,
            max_match_bytes,
        }
    }

    fn spend(&mut self, steps: u64) -> PyResult<()> {
        if let Some(remaining) = self.remaining.checked_sub(steps) {
            self.remaining = remaining;
            Ok(())
        } else {
            self.remaining = 0;
            Err(BudgetExceeded::new_err("regex step budget exhausted"))
        }
    }
}

#[pymodule]
fn _ferrigments(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_class::<Budget>()?;
    module.add_class::<sre::SreSubject>()?;
    module.add_class::<sre::SreRules>()?;
    module.add_class::<sre::SrePattern>()?;
    module.add("BudgetExceeded", module.py().get_type::<BudgetExceeded>())?;
    Ok(())
}
