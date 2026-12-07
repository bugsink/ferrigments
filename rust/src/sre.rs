use std::collections::BTreeMap;

use ferrigments_sre::{Request, ScratchBudget, State, Subject, UnicodeProperties};
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;

use crate::{Budget, BudgetExceeded};

#[pyclass(module = "ferrigments._ferrigments", frozen)]
pub(crate) struct SreSubject {
    codepoints: Vec<u32>,
    unicode: BTreeMap<u32, UnicodeProperties>,
}

#[pymethods]
impl SreSubject {
    #[staticmethod]
    fn ascii(text: &str) -> PyResult<Self> {
        if !text.is_ascii() {
            return Err(PyValueError::new_err("ASCII subject expected"));
        }
        let codepoints = text.bytes().map(u32::from).collect();
        Ok(Self {
            codepoints,
            unicode: BTreeMap::new(),
        })
    }

    #[new]
    fn new(codepoints: Vec<u32>, properties: Vec<(u32, u32, u32, u8)>) -> Self {
        let unicode = properties
            .into_iter()
            .map(|(cp, lower, upper, flags)| {
                (
                    cp,
                    UnicodeProperties {
                        lower,
                        upper,
                        flags,
                    },
                )
            })
            .collect();
        Self {
            codepoints,
            unicode,
        }
    }
}

#[pyclass(module = "ferrigments._ferrigments", frozen)]
pub(crate) struct SrePattern {
    code: Vec<u32>,
    groups: usize,
    empty_is_non_boundary: bool,
}

type Captures = (Vec<Option<(usize, usize)>>, isize);

#[pymethods]
impl SrePattern {
    #[new]
    fn new(code: Vec<u32>, groups: usize, empty_is_non_boundary: bool) -> PyResult<Self> {
        if code.is_empty() {
            return Err(PyValueError::new_err("empty compiled regex"));
        }
        Ok(Self {
            code,
            groups,
            empty_is_non_boundary,
        })
    }

    #[allow(clippy::too_many_arguments)]
    fn execute(
        &self,
        subject: &SreSubject,
        start: usize,
        end: usize,
        search: bool,
        fullmatch: bool,
        must_advance: bool,
        budget: &mut Budget,
    ) -> PyResult<Option<Captures>> {
        let text = Subject {
            codepoints: &subject.codepoints,
            unicode: &subject.unicode,
        };
        let mut request = Request::new(text, start, end, &self.code, fullmatch);
        request.must_advance = must_advance;
        request.empty_is_non_boundary = self.empty_is_non_boundary;
        let scratch = ScratchBudget::new(budget.max_match_bytes);
        let mut state = State::new(&scratch, budget.remaining);
        let matched = if search {
            state.search(request)
        } else {
            state.py_match(&request)
        };
        budget.remaining = state.remaining;
        if scratch.exceeded() {
            return Err(BudgetExceeded::new_err(
                "regex matcher memory limit exhausted",
            ));
        }
        if state.exhausted {
            return Err(BudgetExceeded::new_err("regex step budget exhausted"));
        }
        if !matched {
            return Ok(None);
        }
        let mut spans = Vec::with_capacity(self.groups + 1);
        spans.push(Some((state.start, state.end())));
        for group in 0..self.groups {
            let (start, end) = state.marks.get(group);
            spans.push(start.zip(end));
        }
        Ok(Some((spans, state.marks.last_index())))
    }
}

#[pyclass(module = "ferrigments._ferrigments", frozen)]
pub(crate) struct SreRules(Vec<Py<SrePattern>>);

#[pymethods]
impl SreRules {
    #[new]
    fn new(patterns: Vec<Py<SrePattern>>) -> Self {
        Self(patterns)
    }

    fn first_match(
        &self,
        subject: &SreSubject,
        start: usize,
        end: usize,
        budget: &mut Budget,
    ) -> PyResult<Option<(usize, Captures)>> {
        for (index, pattern) in self.0.iter().enumerate() {
            if let Some(captures) = pattern
                .get()
                .execute(subject, start, end, false, false, false, budget)?
            {
                return Ok(Some((index, captures)));
            }
        }
        Ok(None)
    }
}
