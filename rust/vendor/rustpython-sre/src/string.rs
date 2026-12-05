use std::collections::BTreeMap;

#[derive(Clone, Copy, Debug, Default)]
pub(crate) struct StringCursor {
    pub position: usize,
}

#[derive(Clone, Copy, Debug)]
pub struct UnicodeProperties {
    pub lower: u32,
    pub upper: u32,
    pub flags: u8,
}

#[derive(Clone, Copy, Debug)]
pub struct Subject<'a> {
    pub codepoints: &'a [u32],
    pub unicode: &'a BTreeMap<u32, UnicodeProperties>,
}

impl Subject<'_> {
    pub(crate) fn count(self) -> usize {
        self.codepoints.len()
    }

    pub(crate) fn create_cursor(self, position: usize) -> StringCursor {
        StringCursor { position }
    }

    pub(crate) fn adjust_cursor(self, cursor: &mut StringCursor, position: usize) {
        cursor.position = position;
    }

    pub(crate) fn is_word(self, ch: u32) -> bool {
        is_word(ch) || self.unicode.get(&ch).is_some_and(|p| p.flags & 1 != 0)
    }

    pub(crate) fn is_space(self, ch: u32) -> bool {
        matches!(ch, 0x09..=0x0d | 0x1c..=0x20)
            || self.unicode.get(&ch).is_some_and(|p| p.flags & 2 != 0)
    }

    pub(crate) fn is_digit(self, ch: u32) -> bool {
        is_digit(ch) || self.unicode.get(&ch).is_some_and(|p| p.flags & 4 != 0)
    }

    pub(crate) fn lower(self, ch: u32) -> u32 {
        if ch < 0x80 {
            lower_ascii(ch)
        } else {
            self.unicode.get(&ch).map_or(ch, |p| p.lower)
        }
    }

    pub(crate) fn upper(self, ch: u32) -> u32 {
        if ch < 0x80 {
            (ch as u8).to_ascii_uppercase() as u32
        } else {
            self.unicode.get(&ch).map_or(ch, |p| p.upper)
        }
    }
}

pub(crate) fn is_word(ch: u32) -> bool {
    ch == u32::from(b'_') || u8::try_from(ch).is_ok_and(|c| c.is_ascii_alphanumeric())
}

pub(crate) fn is_space(ch: u32) -> bool {
    matches!(ch, 0x09..=0x0d | 0x20)
}

pub(crate) fn is_digit(ch: u32) -> bool {
    matches!(ch, 0x30..=0x39)
}

pub(crate) const fn is_linebreak(ch: u32) -> bool {
    ch == b'\n' as u32
}

pub(crate) const fn is_uni_linebreak(ch: u32) -> bool {
    matches!(ch, 0x0a..=0x0d | 0x1c..=0x1e | 0x85 | 0x2028 | 0x2029)
}

pub(crate) fn lower_ascii(ch: u32) -> u32 {
    u8::try_from(ch).map_or(ch, |c| c.to_ascii_lowercase() as u32)
}

pub(crate) fn is_loc_word(ch: u32) -> bool {
    is_word(ch)
}

pub(crate) fn lower_locate(ch: u32) -> u32 {
    lower_ascii(ch)
}

pub(crate) fn upper_locate(ch: u32) -> u32 {
    u8::try_from(ch).map_or(ch, |c| c.to_ascii_uppercase() as u32)
}
