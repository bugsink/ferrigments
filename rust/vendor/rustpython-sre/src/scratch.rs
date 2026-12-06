use std::cell::Cell;
use std::mem::size_of;
use std::ops::{Deref, DerefMut};

/// Capacity of the temporary vectors that are live during one regex call.
#[derive(Debug)]
pub struct ScratchBudget {
    limit: usize,
    used: Cell<usize>,
    exceeded: Cell<bool>,
}

impl ScratchBudget {
    pub fn new(limit: usize) -> Self {
        Self {
            limit,
            used: Cell::new(0),
            exceeded: Cell::new(false),
        }
    }

    pub fn exceeded(&self) -> bool {
        self.exceeded.get()
    }

    fn fail(&self) -> bool {
        self.exceeded.set(true);
        false
    }
}

#[derive(Debug)]
pub(crate) struct ScratchVec<'a, T> {
    data: Vec<T>,
    budget: &'a ScratchBudget,
}

impl<'a, T> ScratchVec<'a, T> {
    pub(crate) fn new(budget: &'a ScratchBudget) -> Self {
        Self {
            data: Vec::new(),
            budget,
        }
    }

    fn reserve_to(&mut self, capacity: usize) -> bool {
        if capacity <= self.data.capacity() {
            return true;
        }

        let Some(requested) = capacity.checked_mul(size_of::<T>()) else {
            return self.budget.fail();
        };
        // Include both buffers in the check: realloc may have to allocate
        // the new one before the old one is freed.
        let used = self.budget.used.get();
        let old_capacity = self.data.capacity() * size_of::<T>();
        if requested > self.budget.limit.saturating_sub(used)
            || self
                .data
                .try_reserve_exact(capacity - self.data.len())
                .is_err()
        {
            return self.budget.fail();
        }

        let total = used - old_capacity + self.data.capacity() * size_of::<T>();
        self.budget.used.set(total);
        if total > self.budget.limit {
            return self.budget.fail();
        }
        true
    }

    pub(crate) fn push(&mut self, item: T) -> bool {
        if self.data.len() == self.data.capacity() {
            let capacity = self.data.capacity().saturating_mul(2).max(4);
            if !self.reserve_to(capacity) {
                return false;
            }
        }
        self.data.push(item);
        true
    }

    pub(crate) fn pop(&mut self) -> Option<T> {
        self.data.pop()
    }

    pub(crate) fn truncate(&mut self, len: usize) {
        self.data.truncate(len);
    }

    pub(crate) fn clear(&mut self) {
        self.data.clear();
    }
}

impl<T: Copy> ScratchVec<'_, T> {
    pub(crate) fn resize(&mut self, len: usize, item: T) -> bool {
        if len > self.data.capacity()
            && !self.reserve_to(len.max(self.data.capacity().saturating_mul(2)).max(4))
        {
            return false;
        }
        self.data.resize(len, item);
        true
    }

    pub(crate) fn copy_from(&mut self, source: &[T]) -> bool {
        if !self.reserve_to(source.len()) {
            return false;
        }
        self.data.clear();
        self.data.extend_from_slice(source);
        true
    }
}

impl<T> Deref for ScratchVec<'_, T> {
    type Target = [T];

    fn deref(&self) -> &[T] {
        &self.data
    }
}

impl<T> DerefMut for ScratchVec<'_, T> {
    fn deref_mut(&mut self) -> &mut [T] {
        &mut self.data
    }
}

impl<T> Drop for ScratchVec<'_, T> {
    fn drop(&mut self) {
        self.budget
            .used
            .set(self.budget.used.get() - self.data.capacity() * size_of::<T>());
    }
}

#[cfg(test)]
mod tests {
    use super::{ScratchBudget, ScratchVec};

    #[test]
    fn buffers_share_one_limit_and_release_capacity_when_dropped() {
        let budget = ScratchBudget::new(8);
        let mut parent = ScratchVec::<u8>::new(&budget);
        assert!(parent.copy_from(b"abcd"));
        {
            let mut child = ScratchVec::<u8>::new(&budget);
            assert!(child.copy_from(b"efgh"));
            assert_eq!(budget.used.get(), 8);
        }

        assert_eq!(budget.used.get(), 4);
        let mut child = ScratchVec::<u8>::new(&budget);
        assert!(!child.copy_from(b"efghi"));
        assert!(budget.exceeded());
        assert_eq!(budget.used.get(), 4);
    }

    #[test]
    fn growing_a_vector_counts_the_old_and_new_buffers() {
        let budget = ScratchBudget::new(11);
        let mut scratch = ScratchVec::<u8>::new(&budget);
        assert!(scratch.copy_from(b"abcd"));
        assert!(!scratch.push(b'e'));
        assert_eq!(&*scratch, b"abcd");
        assert_eq!(budget.used.get(), 4);
    }
}
