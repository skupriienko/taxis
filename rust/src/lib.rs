#![forbid(unsafe_code)]

pub mod json {
    use std::collections::BTreeMap;

    /// Minimal zero-dependency JSON value representation for worker IPC.
    #[derive(Debug, Clone, PartialEq)]
    pub enum JsonValue {
        Null,
        Bool(bool),
        Int(i64),
        Float(f64),
        Str(String),
        Array(Vec<JsonValue>),
        Object(BTreeMap<String, JsonValue>),
    }

    impl JsonValue {
        pub fn as_str(&self) -> Option<&str> {
            match self {
                JsonValue::Str(s) => Some(s.as_str()),
                _ => None,
            }
        }

        pub fn as_bool(&self) -> Option<bool> {
            match self {
                JsonValue::Bool(b) => Some(*b),
                _ => None,
            }
        }

        pub fn as_f64(&self) -> Option<f64> {
            match self {
                JsonValue::Float(f) => Some(*f),
                JsonValue::Int(i) => Some(*i as f64),
                _ => None,
            }
        }

        pub fn as_i64(&self) -> Option<i64> {
            match self {
                JsonValue::Int(i) => Some(*i),
                JsonValue::Float(f) if f.is_finite() && f.fract() == 0.0 => Some(*f as i64),
                _ => None,
            }
        }

        pub fn as_array(&self) -> Option<&[JsonValue]> {
            match self {
                JsonValue::Array(a) => Some(a.as_slice()),
                _ => None,
            }
        }

        pub fn as_object(&self) -> Option<&BTreeMap<String, JsonValue>> {
            match self {
                JsonValue::Object(m) => Some(m),
                _ => None,
            }
        }

        pub fn to_json_string(&self) -> String {
            let mut out = String::new();
            self.write_json(&mut out);
            out
        }

        fn write_json(&self, out: &mut String) {
            match self {
                JsonValue::Null => out.push_str("null"),
                JsonValue::Bool(b) => out.push_str(if *b { "true" } else { "false" }),
                JsonValue::Int(i) => out.push_str(&format!("{i}")),
                JsonValue::Float(n) => {
                    if !n.is_finite() {
                        out.push_str("null");
                    } else if *n == 0.0 {
                        out.push_str("0.0");
                    } else {
                        let s = format!("{n}");
                        out.push_str(&s);
                        if !s.contains('.') && !s.contains('e') && !s.contains('E') {
                            out.push_str(".0");
                        }
                    }
                }
                JsonValue::Str(s) => write_escaped_str(s, out),
                JsonValue::Array(arr) => {
                    out.push('[');
                    for (i, item) in arr.iter().enumerate() {
                        if i > 0 {
                            out.push(',');
                        }
                        item.write_json(out);
                    }
                    out.push(']');
                }
                JsonValue::Object(map) => {
                    out.push('{');
                    for (i, (k, v)) in map.iter().enumerate() {
                        if i > 0 {
                            out.push(',');
                        }
                        write_escaped_str(k, out);
                        out.push(':');
                        v.write_json(out);
                    }
                    out.push('}');
                }
            }
        }
    }

    fn write_escaped_str(s: &str, out: &mut String) {
        out.push('"');
        for ch in s.chars() {
            match ch {
                '"' => out.push_str("\\\""),
                '\\' => out.push_str("\\\\"),
                '\x08' => out.push_str("\\b"),
                '\x0c' => out.push_str("\\f"),
                '\n' => out.push_str("\\n"),
                '\r' => out.push_str("\\r"),
                '\t' => out.push_str("\\t"),
                c if (c as u32) < 0x20 => {
                    out.push_str(&format!("\\u{:04x}", c as u32));
                }
                c => out.push(c),
            }
        }
        out.push('"');
    }

    pub fn parse_json(input: &str) -> Result<JsonValue, String> {
        let mut parser = Parser {
            bytes: input.as_bytes(),
            pos: 0,
        };
        let val = parser.parse_value()?;
        parser.skip_ws();
        if parser.pos != parser.bytes.len() {
            return Err("Trailing characters after JSON value".to_string());
        }
        Ok(val)
    }

    struct Parser<'a> {
        bytes: &'a [u8],
        pos: usize,
    }

    impl<'a> Parser<'a> {
        fn skip_ws(&mut self) {
            while self.pos < self.bytes.len() && self.bytes[self.pos].is_ascii_whitespace() {
                self.pos += 1;
            }
        }

        fn peek(&self) -> Option<u8> {
            self.bytes.get(self.pos).copied()
        }

        fn parse_value(&mut self) -> Result<JsonValue, String> {
            self.skip_ws();
            match self.peek() {
                Some(b'n') => self.parse_null(),
                Some(b't') | Some(b'f') => self.parse_bool(),
                Some(b'"') => self.parse_string().map(JsonValue::Str),
                Some(b'[') => self.parse_array(),
                Some(b'{') => self.parse_object(),
                Some(b'-') | Some(b'0'..=b'9') => self.parse_number(),
                _ => Err("Unexpected token in JSON".to_string()),
            }
        }

        fn parse_null(&mut self) -> Result<JsonValue, String> {
            if self.bytes[self.pos..].starts_with(b"null") {
                self.pos += 4;
                Ok(JsonValue::Null)
            } else {
                Err("Invalid null".to_string())
            }
        }

        fn parse_bool(&mut self) -> Result<JsonValue, String> {
            if self.bytes[self.pos..].starts_with(b"true") {
                self.pos += 4;
                Ok(JsonValue::Bool(true))
            } else if self.bytes[self.pos..].starts_with(b"false") {
                self.pos += 5;
                Ok(JsonValue::Bool(false))
            } else {
                Err("Invalid bool".to_string())
            }
        }

        fn parse_number(&mut self) -> Result<JsonValue, String> {
            let start = self.pos;
            if self.peek() == Some(b'-') {
                self.pos += 1;
            }
            let mut is_float = false;
            while let Some(b) = self.peek() {
                if b.is_ascii_digit() {
                    self.pos += 1;
                } else if matches!(b, b'.' | b'e' | b'E') {
                    is_float = true;
                    self.pos += 1;
                } else if matches!(b, b'+' | b'-') && self.pos > start {
                    let prev = self.bytes[self.pos - 1];
                    if matches!(prev, b'e' | b'E') {
                        self.pos += 1;
                    } else {
                        break;
                    }
                } else {
                    break;
                }
            }
            let s = std::str::from_utf8(&self.bytes[start..self.pos]).map_err(|e| e.to_string())?;
            if !is_float {
                if let Ok(i) = s.parse::<i64>() {
                    return Ok(JsonValue::Int(i));
                }
            }
            let n: f64 = s.parse().map_err(|_| format!("Invalid number: {s}"))?;
            if !n.is_finite() {
                return Err(format!("Non-finite number: {s}"));
            }
            Ok(JsonValue::Float(n))
        }

        fn read_hex4(&mut self) -> Result<u16, String> {
            if self.pos + 4 > self.bytes.len() {
                return Err("Invalid \\u escape".to_string());
            }
            let hex = std::str::from_utf8(&self.bytes[self.pos..self.pos + 4])
                .map_err(|e| e.to_string())?;
            let code = u16::from_str_radix(hex, 16).map_err(|e| e.to_string())?;
            self.pos += 4;
            Ok(code)
        }

        fn parse_string(&mut self) -> Result<String, String> {
            if self.peek() != Some(b'"') {
                return Err("Expected '\"'".to_string());
            }
            self.pos += 1;
            let mut out = String::new();
            while self.pos < self.bytes.len() {
                let b = self.bytes[self.pos];
                self.pos += 1;
                if b == b'"' {
                    return Ok(out);
                }
                if b == b'\\' {
                    if self.pos >= self.bytes.len() {
                        return Err("Unterminated escape".to_string());
                    }
                    let esc = self.bytes[self.pos];
                    self.pos += 1;
                    match esc {
                        b'"' => out.push('"'),
                        b'\\' => out.push('\\'),
                        b'/' => out.push('/'),
                        b'b' => out.push('\x08'),
                        b'f' => out.push('\x0c'),
                        b'n' => out.push('\n'),
                        b'r' => out.push('\r'),
                        b't' => out.push('\t'),
                        b'u' => {
                            let code = self.read_hex4()?;
                            if (0xD800..=0xDBFF).contains(&code) {
                                if self.bytes[self.pos..].starts_with(b"\\u") {
                                    self.pos += 2;
                                    let low = self.read_hex4()?;
                                    if !(0xDC00..=0xDFFF).contains(&low) {
                                        return Err("Invalid UTF-16 surrogate pair".to_string());
                                    }
                                    let combined = 0x10000
                                        + (((code as u32 - 0xD800) << 10)
                                            | (low as u32 - 0xDC00));
                                    let ch = char::from_u32(combined)
                                        .ok_or_else(|| "Invalid Unicode scalar".to_string())?;
                                    out.push(ch);
                                } else {
                                    return Err("Unpaired high surrogate".to_string());
                                }
                            } else {
                                let ch = char::from_u32(code as u32)
                                    .ok_or_else(|| "Invalid Unicode scalar".to_string())?;
                                out.push(ch);
                            }
                        }
                        _ => return Err("Unsupported escape".to_string()),
                    }
                } else {
                    let start = self.pos - 1;
                    while self.pos < self.bytes.len() && self.bytes[self.pos] >= 0x80 {
                        self.pos += 1;
                    }
                    let slice = std::str::from_utf8(&self.bytes[start..self.pos])
                        .map_err(|e| e.to_string())?;
                    out.push_str(slice);
                }
            }
            Err("Unterminated string".to_string())
        }

        fn parse_array(&mut self) -> Result<JsonValue, String> {
            self.pos += 1;
            let mut items = Vec::new();
            self.skip_ws();
            if self.peek() == Some(b']') {
                self.pos += 1;
                return Ok(JsonValue::Array(items));
            }
            loop {
                items.push(self.parse_value()?);
                self.skip_ws();
                match self.peek() {
                    Some(b',') => self.pos += 1,
                    Some(b']') => {
                        self.pos += 1;
                        return Ok(JsonValue::Array(items));
                    }
                    _ => return Err("Expected ',' or ']'".to_string()),
                }
            }
        }

        fn parse_object(&mut self) -> Result<JsonValue, String> {
            self.pos += 1;
            let mut map = BTreeMap::new();
            self.skip_ws();
            if self.peek() == Some(b'}') {
                self.pos += 1;
                return Ok(JsonValue::Object(map));
            }
            loop {
                self.skip_ws();
                let key = self.parse_string()?;
                self.skip_ws();
                if self.peek() != Some(b':') {
                    return Err("Expected ':'".to_string());
                }
                self.pos += 1;
                let val = self.parse_value()?;
                map.insert(key, val);
                self.skip_ws();
                match self.peek() {
                    Some(b',') => self.pos += 1,
                    Some(b'}') => {
                        self.pos += 1;
                        return Ok(JsonValue::Object(map));
                    }
                    _ => return Err("Expected ',' or '}'".to_string()),
                }
            }
        }
    }
}

pub(crate) mod common {
    use std::collections::BTreeSet;

    use crate::json::JsonValue;

    pub fn round_half_away(value: f64, decimals: i32) -> f64 {
        let scale = 10_f64.powi(decimals);
        let scaled = value.abs() * scale;
        let rounded = (scaled + 0.5).floor() / scale;
        if rounded == 0.0 {
            0.0
        } else if value < 0.0 {
            -rounded
        } else {
            rounded
        }
    }

    pub fn round6(value: f64) -> f64 {
        round_half_away(value, 6)
    }

    pub fn round8(value: f64) -> f64 {
        round_half_away(value, 8)
    }

    pub fn norm_path(path: &str) -> String {
        let mut p = path.trim().to_string();
        while let Some(rest) = p.strip_prefix("./") {
            p = rest.to_string();
        }
        while p.contains("//") {
            p = p.replace("//", "/");
        }
        if p.len() > 1 {
            while p.ends_with('/') && p.len() > 1 {
                p.pop();
            }
        }
        p
    }

    pub fn extract_norm_paths(val: Option<&JsonValue>) -> Vec<String> {
        let Some(arr) = val.and_then(|v| v.as_array()) else {
            return Vec::new();
        };
        let mut seen = BTreeSet::new();
        let mut out = Vec::new();
        for item in arr {
            if let Some(s) = item.as_str() {
                let norm = norm_path(s);
                if !norm.is_empty() && seen.insert(norm.clone()) {
                    out.push(norm);
                }
            }
        }
        out
    }

    pub fn extract_norm_deps(val: Option<&JsonValue>) -> Vec<String> {
        let Some(arr) = val.and_then(|v| v.as_array()) else {
            return Vec::new();
        };
        let mut seen = BTreeSet::new();
        let mut out = Vec::new();
        for item in arr {
            if let Some(s) = item.as_str() {
                let trimmed = s.trim().to_string();
                if !trimmed.is_empty() && seen.insert(trimmed.clone()) {
                    out.push(trimmed);
                }
            }
        }
        out
    }
}

pub mod bwm {
    use std::collections::{BTreeMap, HashSet};

    use crate::common::{round6, round8};
    use crate::json::JsonValue;

    const REZAEI_CI_TABLE: [(f64, f64); 9] = [
        (1.0, 0.0),
        (2.0, 0.44),
        (3.0, 1.0),
        (4.0, 1.63),
        (5.0, 2.30),
        (6.0, 3.00),
        (7.0, 3.73),
        (8.0, 4.47),
        (9.0, 5.23),
    ];

    #[derive(Debug, Clone)]
    pub struct BwmResult {
        pub weights: BTreeMap<String, f64>,
        pub xi: f64,
        pub consistency_ratio: f64,
        pub consistent: bool,
    }

    fn interpolate_rezaei_ci(a_bw: f64) -> f64 {
        let x = a_bw.clamp(1.0, 9.0);
        for i in 0..(REZAEI_CI_TABLE.len() - 1) {
            let (x0, y0) = REZAEI_CI_TABLE[i];
            let (x1, y1) = REZAEI_CI_TABLE[i + 1];
            if x >= x0 && x <= x1 {
                let t = (x - x0) / (x1 - x0);
                return y0 + t * (y1 - y0);
            }
        }
        REZAEI_CI_TABLE[REZAEI_CI_TABLE.len() - 1].1
    }

    pub fn solve_bwm(
        criteria: &[String],
        best: &str,
        worst: &str,
        best_to_others: &BTreeMap<String, f64>,
        others_to_worst: &BTreeMap<String, f64>,
    ) -> Result<BwmResult, String> {
        let mut dedup: Vec<String> = Vec::new();
        let mut seen: HashSet<String> = HashSet::new();
        for c in criteria {
            let cs = c.trim().to_string();
            if !cs.is_empty() && seen.insert(cs.clone()) {
                dedup.push(cs);
            }
        }
        if dedup.is_empty() {
            return Err("criteria must be a non-empty list".to_string());
        }
        if !seen.contains(best) {
            return Err(format!("best criterion '{best}' is not in criteria"));
        }
        if !seen.contains(worst) {
            return Err(format!("worst criterion '{worst}' is not in criteria"));
        }
        let n = dedup.len();
        if n > 1 && best == worst {
            return Err("best and worst criteria must be distinct when len(criteria) > 1".to_string());
        }

        if n == 1 {
            let mut weights = BTreeMap::new();
            weights.insert(dedup[0].clone(), 1.0);
            return Ok(BwmResult {
                weights,
                xi: 0.0,
                consistency_ratio: 0.0,
                consistent: true,
            });
        }

        let mut a_b: Vec<f64> = Vec::with_capacity(n);
        let mut a_w: Vec<f64> = Vec::with_capacity(n);
        for c in &dedup {
            let val_b = if c == best {
                best_to_others.get(c).copied().unwrap_or(1.0)
            } else if c == worst && !best_to_others.contains_key(c) {
                others_to_worst
                    .get(best)
                    .copied()
                    .ok_or_else(|| format!("Missing best_to_others entry for '{c}'"))?
            } else {
                best_to_others
                    .get(c)
                    .copied()
                    .ok_or_else(|| format!("Missing best_to_others entry for '{c}'"))?
            };
            if !val_b.is_finite() || !(1.0..=9.0).contains(&val_b) {
                return Err(format!("best_to_others['{c}'] must be in [1, 9], got {val_b}"));
            }
            a_b.push(val_b);

            let val_w = if c == worst {
                others_to_worst.get(c).copied().unwrap_or(1.0)
            } else if c == best && !others_to_worst.contains_key(c) {
                best_to_others
                    .get(worst)
                    .copied()
                    .ok_or_else(|| format!("Missing others_to_worst entry for '{c}'"))?
            } else {
                others_to_worst
                    .get(c)
                    .copied()
                    .ok_or_else(|| format!("Missing others_to_worst entry for '{c}'"))?
            };
            if !val_w.is_finite() || !(1.0..=9.0).contains(&val_w) {
                return Err(format!("others_to_worst['{c}'] must be in [1, 9], got {val_w}"));
            }
            a_w.push(val_w);
        }

        let idx_b = dedup.iter().position(|c| c == best).unwrap();
        let idx_w = dedup.iter().position(|c| c == worst).unwrap();
        let a_bw = a_b[idx_w];
        let a_bw_rev = a_w[idx_b];
        let others: Vec<usize> = (0..n).filter(|&i| i != idx_b && i != idx_w).collect();
        let eps = 1e-6_f64;

        let check_feasible = |xi: f64| -> Option<Vec<f64>> {
            let mut lower_lines: Vec<(f64, f64)> = vec![
                (0.0, eps),
                (1.0 / a_bw, -xi / a_bw),
                (1.0 / a_bw_rev, -xi / a_bw_rev),
            ];
            let mut upper_lines: Vec<(f64, f64)> = vec![
                (0.0, 1.0),
                (1.0 / a_bw, xi / a_bw),
                (1.0 / a_bw_rev, xi / a_bw_rev),
            ];
            let mut wb_lo = eps;
            let mut wb_hi = 1.0_f64;
            for &j in &others {
                wb_lo = wb_lo.max(eps * a_b[j] - xi);
                lower_lines.push((0.0, (eps - xi) / a_w[j]));
                let inv_prod = 1.0 / (a_b[j] * a_w[j]);
                let margin = (xi + a_b[j] * xi) * inv_prod;
                lower_lines.push((inv_prod, -margin));
                upper_lines.push((inv_prod, margin));
            }

            for &(alpha, beta) in &lower_lines {
                for &(gamma, delta) in &upper_lines {
                    let coef = alpha - gamma;
                    let rhs = delta - beta;
                    if coef.abs() <= 1e-15 {
                        if rhs < -1e-12 {
                            return None;
                        }
                    } else if coef > 0.0 {
                        wb_hi = wb_hi.min(rhs / coef);
                    } else {
                        wb_lo = wb_lo.max(rhs / coef);
                    }
                }
            }

            if wb_lo > wb_hi + 1e-12 {
                return None;
            }
            if wb_lo > wb_hi {
                wb_hi = wb_lo;
            }

            let ww_bounds = |wb: f64| -> (f64, f64) {
                let mut lo = f64::NEG_INFINITY;
                for &(alpha, beta) in &lower_lines {
                    lo = lo.max(alpha * wb + beta);
                }
                let mut hi = f64::INFINITY;
                for &(gamma, delta) in &upper_lines {
                    hi = hi.min(gamma * wb + delta);
                }
                if lo > hi {
                    hi = lo;
                }
                (lo, hi)
            };

            let weight_sums = |wb: f64, ww: f64| -> (f64, f64) {
                let mut s_lo = wb + ww;
                let mut s_hi = wb + ww;
                for &j in &others {
                    let lj = ((wb - xi) / a_b[j]).max(a_w[j] * ww - xi).max(eps);
                    let mut uj = ((wb + xi) / a_b[j]).min(a_w[j] * ww + xi).min(1.0);
                    if lj > uj {
                        uj = lj;
                    }
                    s_lo += lj;
                    s_hi += uj;
                }
                (s_lo, s_hi)
            };

            let (_, ww_hi_max) = ww_bounds(wb_hi);
            let (ww_lo_min, _) = ww_bounds(wb_lo);
            let (_, s_max) = weight_sums(wb_hi, ww_hi_max);
            let (s_min, _) = weight_sums(wb_lo, ww_lo_min);
            if s_min > 1.0 + 1e-12 || s_max < 1.0 - 1e-12 {
                return None;
            }

            let mut l_lo = wb_lo;
            let mut l_hi = wb_hi;
            for _ in 0..50 {
                let mid = 0.5 * (l_lo + l_hi);
                let (_, ww_h) = ww_bounds(mid);
                let (_, su) = weight_sums(mid, ww_h);
                if su >= 1.0 - 1e-12 {
                    l_hi = mid;
                } else {
                    l_lo = mid;
                }
            }
            let wb_left = l_hi;

            let mut r_lo = wb_lo;
            let mut r_hi = wb_hi;
            for _ in 0..50 {
                let mid = 0.5 * (r_lo + r_hi);
                let (ww_l, _) = ww_bounds(mid);
                let (sl, _) = weight_sums(mid, ww_l);
                if sl <= 1.0 + 1e-12 {
                    r_lo = mid;
                } else {
                    r_hi = mid;
                }
            }
            let wb_right = r_lo;
            let wb_star = 0.5 * (wb_left + wb_right);

            let (ww_lo, ww_hi) = ww_bounds(wb_star);
            let mut wl_lo = ww_lo;
            let mut wl_hi = ww_hi;
            for _ in 0..50 {
                let mid = 0.5 * (wl_lo + wl_hi);
                let (_, su) = weight_sums(wb_star, mid);
                if su >= 1.0 - 1e-12 {
                    wl_hi = mid;
                } else {
                    wl_lo = mid;
                }
            }
            let ww_left = wl_hi;

            let mut wr_lo = ww_lo;
            let mut wr_hi = ww_hi;
            for _ in 0..50 {
                let mid = 0.5 * (wr_lo + wr_hi);
                let (sl, _) = weight_sums(wb_star, mid);
                if sl <= 1.0 + 1e-12 {
                    wr_lo = mid;
                } else {
                    wr_hi = mid;
                }
            }
            let ww_right = wr_lo;
            let ww_star = 0.5 * (ww_left + ww_right);

            let (s_lo, s_hi) = weight_sums(wb_star, ww_star);
            let span = s_hi - s_lo;
            let t = if span <= 1e-15 {
                0.5
            } else {
                ((1.0 - s_lo) / span).clamp(0.0, 1.0)
            };

            let mut weights = vec![0.0_f64; n];
            weights[idx_b] = wb_star;
            weights[idx_w] = ww_star;
            for &j in &others {
                let lj = ((wb_star - xi) / a_b[j])
                    .max(a_w[j] * ww_star - xi)
                    .max(eps);
                let mut uj = ((wb_star + xi) / a_b[j])
                    .min(a_w[j] * ww_star + xi)
                    .min(1.0);
                if lj > uj {
                    uj = lj;
                }
                weights[j] = lj + t * (uj - lj);
            }

            let total: f64 = weights.iter().sum();
            if total > 0.0 {
                for w in &mut weights {
                    *w /= total;
                }
            }
            Some(weights)
        };

        let mut solved = check_feasible(0.0);
        if solved.is_none() {
            let mut lo = 0.0_f64;
            let mut hi = 1.0_f64;
            for _ in 0..60 {
                let mid = 0.5 * (lo + hi);
                if check_feasible(mid).is_some() {
                    hi = mid;
                } else {
                    lo = mid;
                }
            }
            solved = check_feasible(hi)
                .or_else(|| check_feasible((hi + 1e-11).min(1.0)))
                .or_else(|| Some(vec![1.0 / (n as f64); n]));
        }
        let solved = solved.unwrap();

        let mut xi_actual = (solved[idx_b] - a_bw * solved[idx_w])
            .abs()
            .max((solved[idx_b] - a_bw_rev * solved[idx_w]).abs());
        for &j in &others {
            xi_actual = xi_actual
                .max((solved[idx_b] - a_b[j] * solved[j]).abs())
                .max((solved[j] - a_w[j] * solved[idx_w]).abs());
        }

        let ci = interpolate_rezaei_ci(a_bw);
        let cr = if ci <= 1e-12 {
            if xi_actual <= 1e-9 {
                0.0
            } else {
                xi_actual
            }
        } else {
            xi_actual / ci
        };
        let consistent = cr <= 0.1 || xi_actual <= 0.05;

        let mut rounded: Vec<f64> = solved.iter().map(|&w| round8(w)).collect();
        let sum_rounded: f64 = rounded.iter().sum();
        let residual = round8(1.0 - sum_rounded);
        if residual != 0.0 {
            rounded[idx_b] = round8(rounded[idx_b] + residual);
        }

        let mut weights = BTreeMap::new();
        for (i, c) in dedup.iter().enumerate() {
            weights.insert(c.clone(), rounded[i]);
        }

        Ok(BwmResult {
            weights,
            xi: round6(xi_actual),
            consistency_ratio: round6(cr),
            consistent,
        })
    }

    pub fn handle_solve_bwm(payload: &BTreeMap<String, JsonValue>) -> Result<JsonValue, String> {
        let criteria_arr = payload
            .get("criteria")
            .and_then(|v| v.as_array())
            .ok_or_else(|| "Missing 'criteria' array in payload".to_string())?;
        let criteria: Vec<String> = criteria_arr
            .iter()
            .filter_map(|v| v.as_str().map(|s| s.trim().to_string()))
            .collect();
        let best = payload
            .get("best")
            .and_then(|v| v.as_str())
            .ok_or_else(|| "Missing 'best' string in payload".to_string())?;
        let worst = payload
            .get("worst")
            .and_then(|v| v.as_str())
            .ok_or_else(|| "Missing 'worst' string in payload".to_string())?;
        let b2o_obj = payload
            .get("best_to_others")
            .and_then(|v| v.as_object())
            .ok_or_else(|| "Missing 'best_to_others' object in payload".to_string())?;
        let o2w_obj = payload
            .get("others_to_worst")
            .and_then(|v| v.as_object())
            .ok_or_else(|| "Missing 'others_to_worst' object in payload".to_string())?;

        let mut b2o = BTreeMap::new();
        for (k, v) in b2o_obj {
            let num = v
                .as_f64()
                .ok_or_else(|| format!("Non-numeric best_to_others value for '{k}'"))?;
            b2o.insert(k.clone(), num);
        }
        let mut o2w = BTreeMap::new();
        for (k, v) in o2w_obj {
            let num = v
                .as_f64()
                .ok_or_else(|| format!("Non-numeric others_to_worst value for '{k}'"))?;
            o2w.insert(k.clone(), num);
        }

        let res = solve_bwm(&criteria, best, worst, &b2o, &o2w)?;
        let mut weights_json = BTreeMap::new();
        for (k, v) in res.weights {
            weights_json.insert(k, JsonValue::Float(v));
        }

        let mut out = BTreeMap::new();
        out.insert("weights".to_string(), JsonValue::Object(weights_json));
        out.insert("xi".to_string(), JsonValue::Float(res.xi));
        out.insert(
            "consistency_ratio".to_string(),
            JsonValue::Float(res.consistency_ratio),
        );
        out.insert("consistent".to_string(), JsonValue::Bool(res.consistent));
        Ok(JsonValue::Object(out))
    }
}

pub mod non_overlap {
    use std::collections::{BTreeMap, BTreeSet};

    use crate::common::{extract_norm_paths, round6};
    use crate::json::JsonValue;

    #[derive(Debug, Clone)]
    pub struct Assignment {
        pub agent_id: String,
        pub wave: i64,
        pub cognitive_phase: String,
        pub subject: String,
        pub object: String,
        pub write_paths: Vec<String>,
        pub read_paths: Vec<String>,
        pub target_id: String,
        pub bwm_weights: BTreeMap<String, f64>,
    }

    #[derive(Debug, Clone)]
    pub struct NonOverlapResult {
        pub valid: bool,
        pub violations: Vec<JsonValue>,
        pub diversity_score: f64,
        pub pairwise_min_distance: f64,
    }

    fn pair_capability_distance(p: &[f64], q: &[f64]) -> f64 {
        let mut l2_sq = 0.0_f64;
        let mut jsd = 0.0_f64;
        for (&pi, &qi) in p.iter().zip(q.iter()) {
            let diff = pi - qi;
            l2_sq += diff * diff;
            let mi = 0.5 * (pi + qi);
            if mi > 0.0 {
                if pi > 0.0 {
                    jsd += 0.5 * pi * (pi / mi).log2();
                }
                if qi > 0.0 {
                    jsd += 0.5 * qi * (qi / mi).log2();
                }
            }
        }
        let l2_norm = l2_sq.sqrt() / 2.0_f64.sqrt();
        let js_dist = jsd.clamp(0.0, 1.0).sqrt();
        0.5 * (l2_norm + js_dist)
    }

    fn str_list_json(items: &[String]) -> JsonValue {
        JsonValue::Array(items.iter().map(|s| JsonValue::Str(s.clone())).collect())
    }

    pub fn verify_non_overlap(assignments: &[Assignment]) -> NonOverlapResult {
        let mut violations: Vec<JsonValue> = Vec::new();
        let n = assignments.len();

        let write_sets: Vec<BTreeSet<String>> = assignments
            .iter()
            .map(|a| a.write_paths.iter().cloned().collect())
            .collect();
        let read_sets: Vec<BTreeSet<String>> = assignments
            .iter()
            .map(|a| a.read_paths.iter().cloned().collect())
            .collect();

        for i in 0..n {
            let ai = &assignments[i];
            for j in (i + 1)..n {
                let aj = &assignments[j];
                if ai.wave != aj.wave {
                    continue;
                }
                let wave = ai.wave;

                let waw: Vec<String> = write_sets[i].intersection(&write_sets[j]).cloned().collect();
                if !waw.is_empty() {
                    let mut v = BTreeMap::new();
                    v.insert("type".to_string(), JsonValue::Str("bernstein_waw".to_string()));
                    v.insert("wave".to_string(), JsonValue::Int(wave));
                    v.insert(
                        "agents".to_string(),
                        JsonValue::Array(vec![
                            JsonValue::Str(ai.agent_id.clone()),
                            JsonValue::Str(aj.agent_id.clone()),
                        ]),
                    );
                    v.insert("paths".to_string(), str_list_json(&waw));
                    v.insert(
                        "detail".to_string(),
                        JsonValue::Str(format!(
                            "Write-after-write conflict on {} in wave {wave}",
                            waw.join(", ")
                        )),
                    );
                    violations.push(JsonValue::Object(v));
                }

                let mut raw_war_set: BTreeSet<String> = write_sets[i]
                    .intersection(&read_sets[j])
                    .cloned()
                    .collect();
                for p in write_sets[j].intersection(&read_sets[i]) {
                    raw_war_set.insert(p.clone());
                }
                let raw_war: Vec<String> = raw_war_set.into_iter().collect();
                if !raw_war.is_empty() {
                    let mut v = BTreeMap::new();
                    v.insert(
                        "type".to_string(),
                        JsonValue::Str("bernstein_raw_war".to_string()),
                    );
                    v.insert("wave".to_string(), JsonValue::Int(wave));
                    v.insert(
                        "agents".to_string(),
                        JsonValue::Array(vec![
                            JsonValue::Str(ai.agent_id.clone()),
                            JsonValue::Str(aj.agent_id.clone()),
                        ]),
                    );
                    v.insert("paths".to_string(), str_list_json(&raw_war));
                    v.insert(
                        "detail".to_string(),
                        JsonValue::Str(format!(
                            "Read/write conflict on {} in wave {wave}",
                            raw_war.join(", ")
                        )),
                    );
                    violations.push(JsonValue::Object(v));
                }

                if !ai.target_id.is_empty() && ai.target_id == aj.target_id {
                    let mut pair: BTreeSet<&str> = BTreeSet::new();
                    pair.insert(ai.cognitive_phase.as_str());
                    pair.insert(aj.cognitive_phase.as_str());
                    let is_plan_exec = pair.len() == 2
                        && pair.contains("planning")
                        && pair.contains("execution");
                    let is_exec_ver = pair.len() == 2
                        && pair.contains("execution")
                        && pair.contains("verification");
                    if is_plan_exec || is_exec_ver {
                        let phases_sorted: Vec<String> =
                            pair.into_iter().map(|s| s.to_string()).collect();
                        let mut v = BTreeMap::new();
                        v.insert(
                            "type".to_string(),
                            JsonValue::Str("phase_collision".to_string()),
                        );
                        v.insert("wave".to_string(), JsonValue::Int(wave));
                        v.insert(
                            "target_id".to_string(),
                            JsonValue::Str(ai.target_id.clone()),
                        );
                        v.insert(
                            "agents".to_string(),
                            JsonValue::Array(vec![
                                JsonValue::Str(ai.agent_id.clone()),
                                JsonValue::Str(aj.agent_id.clone()),
                            ]),
                        );
                        v.insert("phases".to_string(), str_list_json(&phases_sorted));
                        v.insert(
                            "detail".to_string(),
                            JsonValue::Str(format!(
                                "Concurrent {}+{} on target '{}' in wave {wave}",
                                phases_sorted[0], phases_sorted[1], ai.target_id
                            )),
                        );
                        violations.push(JsonValue::Object(v));
                    }
                }

                let subj_i = ai.subject.to_lowercase();
                let obj_i = ai.object.to_lowercase();
                let subj_j = aj.subject.to_lowercase();
                let obj_j = aj.object.to_lowercase();
                if !subj_i.is_empty()
                    && !obj_i.is_empty()
                    && subj_i == subj_j
                    && obj_i == obj_j
                {
                    let mut v = BTreeMap::new();
                    v.insert(
                        "type".to_string(),
                        JsonValue::Str("subject_object_collision".to_string()),
                    );
                    v.insert("wave".to_string(), JsonValue::Int(wave));
                    v.insert("subject".to_string(), JsonValue::Str(ai.subject.clone()));
                    v.insert("object".to_string(), JsonValue::Str(ai.object.clone()));
                    v.insert(
                        "agents".to_string(),
                        JsonValue::Array(vec![
                            JsonValue::Str(ai.agent_id.clone()),
                            JsonValue::Str(aj.agent_id.clone()),
                        ]),
                    );
                    v.insert(
                        "detail".to_string(),
                        JsonValue::Str(format!(
                            "Duplicate (subject='{}', object='{}') in wave {wave}",
                            ai.subject, ai.object
                        )),
                    );
                    violations.push(JsonValue::Object(v));
                }
            }
        }

        let mut role_waves: BTreeMap<(String, String), (BTreeSet<i64>, BTreeSet<i64>)> =
            BTreeMap::new();
        for item in assignments {
            if item.agent_id.is_empty() || item.target_id.is_empty() {
                continue;
            }
            let entry = role_waves
                .entry((item.agent_id.clone(), item.target_id.clone()))
                .or_insert_with(|| (BTreeSet::new(), BTreeSet::new()));
            if matches!(item.cognitive_phase.as_str(), "execution" | "author") {
                entry.0.insert(item.wave);
            } else if matches!(item.cognitive_phase.as_str(), "verification" | "verifier") {
                entry.1.insert(item.wave);
            }
        }

        for ((aid, tid), (author_waves, verifier_waves)) in role_waves {
            if !author_waves.is_empty() && !verifier_waves.is_empty() {
                let mut all_waves: BTreeSet<i64> = author_waves;
                for w in verifier_waves {
                    all_waves.insert(w);
                }
                let mut v = BTreeMap::new();
                v.insert(
                    "type".to_string(),
                    JsonValue::Str("author_verifier_conflict".to_string()),
                );
                v.insert("target_id".to_string(), JsonValue::Str(tid.clone()));
                v.insert("agent_id".to_string(), JsonValue::Str(aid.clone()));
                v.insert(
                    "waves".to_string(),
                    JsonValue::Array(all_waves.into_iter().map(JsonValue::Int).collect()),
                );
                v.insert(
                    "detail".to_string(),
                    JsonValue::Str(format!(
                        "Agent '{aid}' acts as both author/execution and verifier/verification on target '{tid}'"
                    )),
                );
                violations.push(JsonValue::Object(v));
            }
        }

        let weighted: Vec<&BTreeMap<String, f64>> = assignments
            .iter()
            .filter(|a| !a.bwm_weights.is_empty())
            .map(|a| &a.bwm_weights)
            .collect();

        let (diversity_score, pairwise_min_distance) = if weighted.len() < 2 {
            (0.0, 0.0)
        } else {
            let mut key_set = BTreeSet::new();
            for w in &weighted {
                for k in w.keys() {
                    key_set.insert(k.clone());
                }
            }
            let keys: Vec<String> = key_set.into_iter().collect();
            let m = keys.len();
            let mut probs: Vec<Vec<f64>> = Vec::with_capacity(weighted.len());
            for w in &weighted {
                let mut vec = Vec::with_capacity(m);
                let mut total = 0.0_f64;
                for k in &keys {
                    let v = w.get(k).copied().unwrap_or(0.0).max(0.0);
                    total += v;
                    vec.push(v);
                }
                if total > 0.0 {
                    for x in &mut vec {
                        *x /= total;
                    }
                } else {
                    vec.fill(1.0 / (m as f64));
                }
                probs.push(vec);
            }

            let mut dists: Vec<f64> = Vec::new();
            for i in 0..probs.len() {
                for j in (i + 1)..probs.len() {
                    dists.push(pair_capability_distance(&probs[i], &probs[j]));
                }
            }
            let mean_d = dists.iter().sum::<f64>() / (dists.len() as f64);
            let min_d = dists.iter().copied().fold(f64::INFINITY, f64::min);
            (round6(mean_d), round6(min_d))
        };

        NonOverlapResult {
            valid: violations.is_empty(),
            violations,
            diversity_score,
            pairwise_min_distance,
        }
    }

    pub fn handle_verify_non_overlap(
        payload: &BTreeMap<String, JsonValue>,
    ) -> Result<JsonValue, String> {
        let arr = payload
            .get("assignments")
            .and_then(|v| v.as_array())
            .ok_or_else(|| "Missing 'assignments' array in payload".to_string())?;

        let mut assignments = Vec::with_capacity(arr.len());
        for item in arr {
            let obj = item
                .as_object()
                .ok_or_else(|| "Each assignment must be a JSON object".to_string())?;
            let agent_id = obj
                .get("agent_id")
                .and_then(|v| v.as_str())
                .unwrap_or("")
                .trim()
                .to_string();
            let wave = obj.get("wave").and_then(|v| v.as_i64()).unwrap_or(0);
            let cognitive_phase = obj
                .get("cognitive_phase")
                .and_then(|v| v.as_str())
                .unwrap_or("")
                .trim()
                .to_lowercase();
            let subject = obj
                .get("subject")
                .and_then(|v| v.as_str())
                .unwrap_or("")
                .trim()
                .to_string();
            let object = obj
                .get("object")
                .and_then(|v| v.as_str())
                .unwrap_or("")
                .trim()
                .to_string();
            let write_paths = extract_norm_paths(obj.get("write_paths"));
            let read_paths = extract_norm_paths(obj.get("read_paths"));
            let target_id = obj
                .get("target_id")
                .and_then(|v| v.as_str())
                .unwrap_or("")
                .trim()
                .to_string();
            let mut bwm_weights = BTreeMap::new();
            if let Some(w_obj) = obj.get("bwm_weights").and_then(|v| v.as_object()) {
                for (k, v) in w_obj {
                    let ks = k.trim().to_string();
                    if !ks.is_empty() {
                        if let Some(num) = v.as_f64() {
                            bwm_weights.insert(ks, num);
                        }
                    }
                }
            }
            assignments.push(Assignment {
                agent_id,
                wave,
                cognitive_phase,
                subject,
                object,
                write_paths,
                read_paths,
                target_id,
                bwm_weights,
            });
        }

        let res = verify_non_overlap(&assignments);
        let mut out = BTreeMap::new();
        out.insert("valid".to_string(), JsonValue::Bool(res.valid));
        out.insert("violations".to_string(), JsonValue::Array(res.violations));
        out.insert(
            "diversity_score".to_string(),
            JsonValue::Float(res.diversity_score),
        );
        out.insert(
            "pairwise_min_distance".to_string(),
            JsonValue::Float(res.pairwise_min_distance),
        );
        Ok(JsonValue::Object(out))
    }
}

pub mod zwicky {
    use std::collections::{BTreeMap, BTreeSet};

    use crate::common::round6;
    use crate::json::JsonValue;

    const COGNITIVE_PHASES: [&str; 6] = [
        "discovery",
        "divergence",
        "planning",
        "reasoning",
        "execution",
        "verification",
    ];

    const BWM_AXES: [&str; 6] = [
        "breadth_recon",
        "divergent_novelty",
        "structural_planning",
        "deep_reasoning",
        "surgical_execution",
        "adversarial_skepticism",
    ];

    const RISK_DOORS: [&str; 3] = ["READ_ONLY", "TWO_WAY_DOOR", "ONE_WAY_DOOR"];

    #[derive(Debug, Clone)]
    pub struct ZwickyProfile {
        pub id: String,
        pub cognitive_phase: String,
        pub bwm_best: String,
        pub risk_door: String,
        pub domain: String,
    }

    #[derive(Debug, Clone)]
    pub struct ZwickyResult {
        pub occupied_cells: usize,
        pub total_profiles: usize,
        pub coverage_ratio: f64,
        pub phase_counts: BTreeMap<String, i64>,
        pub best_axis_counts: BTreeMap<String, i64>,
        pub underrepresented_axes: Vec<String>,
        pub recommended_niches: Vec<JsonValue>,
    }

    fn canonical_axis_for_phase(phase: &str) -> (&'static str, &'static str) {
        match phase {
            "discovery" => ("breadth_recon", "READ_ONLY"),
            "divergence" => ("divergent_novelty", "READ_ONLY"),
            "planning" => ("structural_planning", "TWO_WAY_DOOR"),
            "reasoning" => ("deep_reasoning", "READ_ONLY"),
            "execution" => ("surgical_execution", "TWO_WAY_DOOR"),
            "verification" => ("adversarial_skepticism", "READ_ONLY"),
            _ => ("breadth_recon", "READ_ONLY"),
        }
    }

    fn canonical_phase_for_axis(axis: &str) -> (&'static str, &'static str) {
        match axis {
            "breadth_recon" => ("discovery", "READ_ONLY"),
            "divergent_novelty" => ("divergence", "READ_ONLY"),
            "structural_planning" => ("planning", "TWO_WAY_DOOR"),
            "deep_reasoning" => ("reasoning", "READ_ONLY"),
            "surgical_execution" => ("execution", "TWO_WAY_DOOR"),
            "adversarial_skepticism" => ("verification", "READ_ONLY"),
            _ => ("discovery", "READ_ONLY"),
        }
    }

    pub fn score_zwicky_box(profiles: &[ZwickyProfile]) -> ZwickyResult {
        let total_profiles = profiles.len();
        let mut phase_counts: BTreeMap<String, i64> = BTreeMap::new();
        for p in COGNITIVE_PHASES {
            phase_counts.insert(p.to_string(), 0);
        }
        let mut best_axis_counts: BTreeMap<String, i64> = BTreeMap::new();
        for a in BWM_AXES {
            best_axis_counts.insert(a.to_string(), 0);
        }

        let mut occupied_tuples: BTreeSet<(String, String, String, String)> = BTreeSet::new();
        let mut distinct_domains: BTreeSet<String> = BTreeSet::new();
        let mut distinct_doors: BTreeSet<String> =
            RISK_DOORS.iter().map(|s| s.to_string()).collect();

        for p in profiles {
            occupied_tuples.insert((
                p.cognitive_phase.clone(),
                p.bwm_best.clone(),
                p.risk_door.clone(),
                p.domain.clone(),
            ));
            if !p.cognitive_phase.is_empty() {
                *phase_counts.entry(p.cognitive_phase.clone()).or_insert(0) += 1;
            }
            if !p.bwm_best.is_empty() {
                *best_axis_counts.entry(p.bwm_best.clone()).or_insert(0) += 1;
            }
            if !p.domain.is_empty() {
                distinct_domains.insert(p.domain.clone());
            }
            if !p.risk_door.is_empty() {
                distinct_doors.insert(p.risk_door.clone());
            }
        }

        let occupied_cells = occupied_tuples.len();
        let coverage_ratio = if total_profiles == 0 {
            0.0
        } else {
            let num_phases = COGNITIVE_PHASES.len().max(phase_counts.len());
            let num_axes = BWM_AXES.len().max(best_axis_counts.len());
            let num_doors = RISK_DOORS.len().max(distinct_doors.len());
            let num_domains = 1_usize.max(distinct_domains.len());
            let total_possible = num_phases * num_axes * num_doors * num_domains;
            round6((occupied_cells as f64) / (total_possible as f64))
        };

        let mean_axis = (total_profiles as f64) / (BWM_AXES.len() as f64);
        let underrepresented_axes: Vec<String> = BWM_AXES
            .iter()
            .filter(|&&axis| {
                let c = best_axis_counts.get(axis).copied().unwrap_or(0);
                c == 0 || (c as f64) < 0.5 * mean_axis
            })
            .map(|&s| s.to_string())
            .collect();

        let domains_for_rec: Vec<String> = if distinct_domains.is_empty() {
            vec!["general".to_string()]
        } else {
            distinct_domains.into_iter().collect()
        };

        let mut recommended_niches: Vec<JsonValue> = Vec::new();
        let mut seen_rec: BTreeSet<(String, String, String)> = BTreeSet::new();

        'outer: for domain in &domains_for_rec {
            for &phase in &COGNITIVE_PHASES {
                let (axis, default_door) = canonical_axis_for_phase(phase);
                let has_pair = occupied_tuples
                    .iter()
                    .any(|t| t.0 == phase && t.1 == axis && t.3 == *domain);
                let key = (phase.to_string(), axis.to_string(), domain.clone());
                if !has_pair && seen_rec.insert(key) {
                    let mut m = BTreeMap::new();
                    m.insert(
                        "cognitive_phase".to_string(),
                        JsonValue::Str(phase.to_string()),
                    );
                    m.insert("bwm_best".to_string(), JsonValue::Str(axis.to_string()));
                    m.insert(
                        "risk_door".to_string(),
                        JsonValue::Str(default_door.to_string()),
                    );
                    m.insert("domain".to_string(), JsonValue::Str(domain.clone()));
                    m.insert(
                        "reason".to_string(),
                        JsonValue::Str(format!(
                            "uncovered canonical ({phase}, {axis}) niche in domain {domain}"
                        )),
                    );
                    recommended_niches.push(JsonValue::Object(m));
                    if recommended_niches.len() >= 12 {
                        break 'outer;
                    }
                }
            }
        }

        if recommended_niches.len() < 12 {
            let domain = &domains_for_rec[0];
            for axis in &underrepresented_axes {
                let (phase, default_door) = canonical_phase_for_axis(axis);
                let key = (phase.to_string(), axis.clone(), domain.clone());
                if seen_rec.insert(key) {
                    let mut m = BTreeMap::new();
                    m.insert(
                        "cognitive_phase".to_string(),
                        JsonValue::Str(phase.to_string()),
                    );
                    m.insert("bwm_best".to_string(), JsonValue::Str(axis.clone()));
                    m.insert(
                        "risk_door".to_string(),
                        JsonValue::Str(default_door.to_string()),
                    );
                    m.insert("domain".to_string(), JsonValue::Str(domain.clone()));
                    m.insert(
                        "reason".to_string(),
                        JsonValue::Str(format!("underrepresented BWM axis {axis}")),
                    );
                    recommended_niches.push(JsonValue::Object(m));
                    if recommended_niches.len() >= 12 {
                        break;
                    }
                }
            }
        }

        ZwickyResult {
            occupied_cells,
            total_profiles,
            coverage_ratio,
            phase_counts,
            best_axis_counts,
            underrepresented_axes,
            recommended_niches,
        }
    }

    pub fn handle_score_zwicky_box(
        payload: &BTreeMap<String, JsonValue>,
    ) -> Result<JsonValue, String> {
        let arr = payload
            .get("profiles")
            .and_then(|v| v.as_array())
            .ok_or_else(|| "Missing 'profiles' array in payload".to_string())?;

        let mut profiles = Vec::with_capacity(arr.len());
        for item in arr {
            let obj = item
                .as_object()
                .ok_or_else(|| "Each profile must be a JSON object".to_string())?;
            profiles.push(ZwickyProfile {
                id: obj
                    .get("id")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_string(),
                cognitive_phase: obj
                    .get("cognitive_phase")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_lowercase(),
                bwm_best: obj
                    .get("bwm_best")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_lowercase(),
                risk_door: obj
                    .get("risk_door")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_uppercase(),
                domain: obj
                    .get("domain")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_lowercase(),
            });
        }

        let res = score_zwicky_box(&profiles);
        let mut phase_json = BTreeMap::new();
        for (k, v) in res.phase_counts {
            phase_json.insert(k, JsonValue::Int(v));
        }
        let mut axis_json = BTreeMap::new();
        for (k, v) in res.best_axis_counts {
            axis_json.insert(k, JsonValue::Int(v));
        }

        let mut out = BTreeMap::new();
        out.insert(
            "occupied_cells".to_string(),
            JsonValue::Int(res.occupied_cells as i64),
        );
        out.insert(
            "total_profiles".to_string(),
            JsonValue::Int(res.total_profiles as i64),
        );
        out.insert(
            "coverage_ratio".to_string(),
            JsonValue::Float(res.coverage_ratio),
        );
        out.insert("phase_counts".to_string(), JsonValue::Object(phase_json));
        out.insert(
            "best_axis_counts".to_string(),
            JsonValue::Object(axis_json),
        );
        out.insert(
            "underrepresented_axes".to_string(),
            JsonValue::Array(
                res.underrepresented_axes
                    .into_iter()
                    .map(JsonValue::Str)
                    .collect(),
            ),
        );
        out.insert(
            "recommended_niches".to_string(),
            JsonValue::Array(res.recommended_niches),
        );
        Ok(JsonValue::Object(out))
    }
}

pub mod waves {
    use std::collections::{BTreeMap, BTreeSet};

    use crate::common::{extract_norm_deps, extract_norm_paths};
    use crate::json::JsonValue;

    #[derive(Debug, Clone)]
    pub struct WaveTask {
        pub task_id: String,
        pub agent_id: String,
        pub cognitive_phase: String,
        pub write_paths: Vec<String>,
        pub read_paths: Vec<String>,
        pub target_id: String,
        pub depends_on: Vec<String>,
        pub model_tier: String,
    }

    #[derive(Debug, Clone)]
    pub struct WavePackResult {
        pub waves: Vec<Vec<String>>,
        pub task_wave: BTreeMap<String, i64>,
        pub max_parallelism: usize,
        pub tier_counts: BTreeMap<String, i64>,
        pub cycle_detected: bool,
    }

    struct TaskInfo {
        cognitive_phase: String,
        target_id: String,
        write_set: BTreeSet<String>,
        read_set: BTreeSet<String>,
        depends_on: Vec<String>,
    }

    fn tasks_conflict(u: &TaskInfo, v: &TaskInfo) -> bool {
        if !u.write_set.is_disjoint(&v.write_set) {
            return true;
        }
        if !u.write_set.is_disjoint(&v.read_set) || !v.write_set.is_disjoint(&u.read_set) {
            return true;
        }
        if !u.target_id.is_empty() && u.target_id == v.target_id {
            let a = u.cognitive_phase.as_str();
            let b = v.cognitive_phase.as_str();
            if (a == "planning" && b == "execution")
                || (a == "execution" && b == "planning")
                || (a == "execution" && b == "verification")
                || (a == "verification" && b == "execution")
            {
                return true;
            }
        }
        false
    }

    pub fn pack_waves(tasks: &[WaveTask]) -> Result<WavePackResult, String> {
        let mut task_map: BTreeMap<String, TaskInfo> = BTreeMap::new();
        let mut tier_counts: BTreeMap<String, i64> = BTreeMap::new();

        for t in tasks {
            if t.task_id.is_empty() {
                return Err("Every task must have a non-empty task_id".to_string());
            }
            if task_map.contains_key(&t.task_id) {
                return Err(format!("Duplicate task_id '{}'", t.task_id));
            }
            task_map.insert(
                t.task_id.clone(),
                TaskInfo {
                    cognitive_phase: t.cognitive_phase.clone(),
                    target_id: t.target_id.clone(),
                    write_set: t.write_paths.iter().cloned().collect(),
                    read_set: t.read_paths.iter().cloned().collect(),
                    depends_on: t.depends_on.clone(),
                },
            );
            let tier = if t.model_tier.is_empty() {
                "unspecified".to_string()
            } else {
                t.model_tier.clone()
            };
            *tier_counts.entry(tier).or_insert(0) += 1;
        }

        let mut in_degree: BTreeMap<String, usize> = BTreeMap::new();
        let mut dependents: BTreeMap<String, Vec<String>> = BTreeMap::new();
        for tid in task_map.keys() {
            in_degree.insert(tid.clone(), 0);
            dependents.insert(tid.clone(), Vec::new());
        }

        for (tid, info) in &task_map {
            for dep in &info.depends_on {
                if dep == tid {
                    *in_degree.get_mut(tid).unwrap() += 1;
                } else if task_map.contains_key(dep) {
                    *in_degree.get_mut(tid).unwrap() += 1;
                    dependents.get_mut(dep).unwrap().push(tid.clone());
                }
            }
        }

        let mut ready: Vec<String> = in_degree
            .iter()
            .filter_map(|(tid, &deg)| if deg == 0 { Some(tid.clone()) } else { None })
            .collect();
        let mut waves: Vec<Vec<String>> = Vec::new();
        let mut task_wave: BTreeMap<String, i64> = BTreeMap::new();
        let mut wave_idx: i64 = 0;

        while !ready.is_empty() {
            ready.sort();
            let mut placed: Vec<String> = Vec::new();
            let mut deferred: Vec<String> = Vec::new();
            for tid in ready {
                let cand = &task_map[&tid];
                let conflicts = placed.iter().any(|pid| tasks_conflict(cand, &task_map[pid]));
                if conflicts {
                    deferred.push(tid);
                } else {
                    task_wave.insert(tid.clone(), wave_idx);
                    placed.push(tid);
                }
            }
            waves.push(placed.clone());

            let mut next_ready = deferred;
            for pid in &placed {
                for dep_tid in &dependents[pid] {
                    let deg = in_degree.get_mut(dep_tid).unwrap();
                    *deg -= 1;
                    if *deg == 0 {
                        next_ready.push(dep_tid.clone());
                    }
                }
            }
            ready = next_ready;
            wave_idx += 1;
        }

        let cycle_detected = task_wave.len() < task_map.len();
        let max_parallelism = waves.iter().map(Vec::len).max().unwrap_or(0);

        Ok(WavePackResult {
            waves,
            task_wave,
            max_parallelism,
            tier_counts,
            cycle_detected,
        })
    }

    pub fn handle_pack_waves(payload: &BTreeMap<String, JsonValue>) -> Result<JsonValue, String> {
        let arr = payload
            .get("tasks")
            .and_then(|v| v.as_array())
            .ok_or_else(|| "Missing 'tasks' array in payload".to_string())?;

        let mut tasks = Vec::with_capacity(arr.len());
        for item in arr {
            let obj = item
                .as_object()
                .ok_or_else(|| "Each task must be a JSON object".to_string())?;
            tasks.push(WaveTask {
                task_id: obj
                    .get("task_id")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_string(),
                agent_id: obj
                    .get("agent_id")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_string(),
                cognitive_phase: obj
                    .get("cognitive_phase")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_lowercase(),
                write_paths: extract_norm_paths(obj.get("write_paths")),
                read_paths: extract_norm_paths(obj.get("read_paths")),
                target_id: obj
                    .get("target_id")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_string(),
                depends_on: extract_norm_deps(obj.get("depends_on")),
                model_tier: obj
                    .get("model_tier")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_string(),
            });
        }

        let res = pack_waves(&tasks)?;
        let waves_json = JsonValue::Array(
            res.waves
                .into_iter()
                .map(|w| JsonValue::Array(w.into_iter().map(JsonValue::Str).collect()))
                .collect(),
        );
        let mut tw_json = BTreeMap::new();
        for (k, v) in res.task_wave {
            tw_json.insert(k, JsonValue::Int(v));
        }
        let mut tier_json = BTreeMap::new();
        for (k, v) in res.tier_counts {
            tier_json.insert(k, JsonValue::Int(v));
        }

        let mut out = BTreeMap::new();
        out.insert("waves".to_string(), waves_json);
        out.insert("task_wave".to_string(), JsonValue::Object(tw_json));
        out.insert(
            "max_parallelism".to_string(),
            JsonValue::Int(res.max_parallelism as i64),
        );
        out.insert("tier_counts".to_string(), JsonValue::Object(tier_json));
        out.insert(
            "cycle_detected".to_string(),
            JsonValue::Bool(res.cycle_detected),
        );
        Ok(JsonValue::Object(out))
    }
}

use std::collections::BTreeMap;

use bwm::handle_solve_bwm;
use json::JsonValue;
use non_overlap::handle_verify_non_overlap;
use waves::handle_pack_waves;
use zwicky::handle_score_zwicky_box;

pub fn err_response(msg: &str) -> JsonValue {
    let mut m = BTreeMap::new();
    m.insert("ok".to_string(), JsonValue::Bool(false));
    m.insert("error".to_string(), JsonValue::Str(msg.to_string()));
    JsonValue::Object(m)
}

pub fn ok_response(result: JsonValue) -> JsonValue {
    let mut m = BTreeMap::new();
    m.insert("ok".to_string(), JsonValue::Bool(true));
    m.insert("result".to_string(), result);
    JsonValue::Object(m)
}

fn handle_ping() -> Result<JsonValue, String> {
    let mut m = BTreeMap::new();
    m.insert("pong".to_string(), JsonValue::Bool(true));
    m.insert("status".to_string(), JsonValue::Str("ok".to_string()));
    m.insert(
        "version".to_string(),
        JsonValue::Str(env!("CARGO_PKG_VERSION").to_string()),
    );
    Ok(JsonValue::Object(m))
}

pub fn dispatch_request(req: &JsonValue) -> JsonValue {
    let Some(obj) = req.as_object() else {
        return err_response("Request must be a JSON object");
    };
    let Some(op) = obj.get("op").and_then(|v| v.as_str()) else {
        return err_response("Missing or invalid 'op' string");
    };
    let Some(payload) = obj.get("payload").and_then(|v| v.as_object()) else {
        return err_response("Missing or invalid 'payload' object");
    };

    let res = match op {
        "ping" => handle_ping(),
        "solve_bwm" => handle_solve_bwm(payload),
        "verify_non_overlap" => handle_verify_non_overlap(payload),
        "score_zwicky_box" => handle_score_zwicky_box(payload),
        "pack_waves" => handle_pack_waves(payload),
        _ => Err(format!("Unknown op: {op}")),
    };

    match res {
        Ok(val) => ok_response(val),
        Err(msg) => err_response(&msg),
    }
}

#[cfg(test)]
mod tests {
    use std::collections::BTreeMap;

    use super::bwm::solve_bwm;
    use super::dispatch_request;
    use super::json::{parse_json, JsonValue};
    use super::non_overlap::{verify_non_overlap, Assignment};
    use super::waves::{pack_waves, WaveTask};
    use super::zwicky::{score_zwicky_box, ZwickyProfile};

    #[test]
    fn test_ping_ipc() {
        let req = parse_json(r#"{"op":"ping","payload":{}}"#).unwrap();
        let resp = dispatch_request(&req);
        let obj = resp.as_object().unwrap();
        assert_eq!(obj["ok"], JsonValue::Bool(true));
        let res = obj["result"].as_object().unwrap();
        assert_eq!(res["pong"], JsonValue::Bool(true));
        assert_eq!(res["status"].as_str(), Some("ok"));
    }

    #[test]
    fn test_solve_bwm_consistent_and_inconsistent() {
        let criteria = vec![
            "quality".to_string(),
            "price".to_string(),
            "safety".to_string(),
        ];
        let mut b2o = BTreeMap::new();
        b2o.insert("price".to_string(), 1.0);
        b2o.insert("quality".to_string(), 2.0);
        b2o.insert("safety".to_string(), 8.0);
        let mut o2w = BTreeMap::new();
        o2w.insert("price".to_string(), 8.0);
        o2w.insert("quality".to_string(), 4.0);
        o2w.insert("safety".to_string(), 1.0);

        let res = solve_bwm(&criteria, "price", "safety", &b2o, &o2w).unwrap();
        assert!(res.consistent);
        assert!(res.xi < 1e-5);
        let sum_w: f64 = res.weights.values().sum();
        assert!((sum_w - 1.0).abs() < 1e-6);
        assert!((res.weights["price"] - 8.0 / 13.0).abs() < 1e-4);
        assert!((res.weights["quality"] - 4.0 / 13.0).abs() < 1e-4);
        assert!((res.weights["safety"] - 1.0 / 13.0).abs() < 1e-4);

        // Inconsistent case
        let mut b2o_inc = BTreeMap::new();
        b2o_inc.insert("price".to_string(), 1.0);
        b2o_inc.insert("quality".to_string(), 3.0);
        b2o_inc.insert("safety".to_string(), 5.0);
        let mut o2w_inc = BTreeMap::new();
        o2w_inc.insert("price".to_string(), 5.0);
        o2w_inc.insert("quality".to_string(), 4.0);
        o2w_inc.insert("safety".to_string(), 1.0);
        let res_inc = solve_bwm(&criteria, "price", "safety", &b2o_inc, &o2w_inc).unwrap();
        assert!(res_inc.xi > 0.0);
        assert!((res_inc.weights.values().sum::<f64>() - 1.0).abs() < 1e-6);
    }

    #[test]
    fn test_verify_non_overlap_detects_all_violations_and_diversity() {
        let mut w1 = BTreeMap::new();
        w1.insert("breadth_recon".to_string(), 0.7);
        w1.insert("surgical_execution".to_string(), 0.3);
        let mut w2 = BTreeMap::new();
        w2.insert("breadth_recon".to_string(), 0.2);
        w2.insert("surgical_execution".to_string(), 0.8);

        let bad = vec![
            Assignment {
                agent_id: "a1".to_string(),
                wave: 0,
                cognitive_phase: "execution".to_string(),
                subject: "code".to_string(),
                object: "module".to_string(),
                write_paths: vec!["src/a.py".to_string()],
                read_paths: vec!["src/shared.py".to_string()],
                target_id: "mod1".to_string(),
                bwm_weights: w1.clone(),
            },
            Assignment {
                agent_id: "a2".to_string(),
                wave: 0,
                cognitive_phase: "planning".to_string(),
                subject: "code".to_string(),
                object: "module".to_string(),
                write_paths: vec!["src/a.py".to_string(), "src/shared.py".to_string()],
                read_paths: vec![],
                target_id: "mod1".to_string(),
                bwm_weights: w2.clone(),
            },
            Assignment {
                agent_id: "a1".to_string(),
                wave: 1,
                cognitive_phase: "verification".to_string(),
                subject: "audit".to_string(),
                object: "mod1".to_string(),
                write_paths: vec![],
                read_paths: vec!["src/a.py".to_string()],
                target_id: "mod1".to_string(),
                bwm_weights: w1,
            },
        ];

        let res = verify_non_overlap(&bad);
        assert!(!res.valid);
        assert!(res.diversity_score > 0.0);
        assert_eq!(res.pairwise_min_distance, 0.0);
        let types: Vec<&str> = res
            .violations
            .iter()
            .filter_map(|v| v.as_object().and_then(|m| m["type"].as_str()))
            .collect();
        assert!(types.contains(&"bernstein_waw"));
        assert!(types.contains(&"bernstein_raw_war"));
        assert!(types.contains(&"phase_collision"));
        assert!(types.contains(&"subject_object_collision"));
        assert!(types.contains(&"author_verifier_conflict"));
    }

    #[test]
    fn test_score_zwicky_box_and_pack_waves() {
        let profiles = vec![
            ZwickyProfile {
                id: "p1".to_string(),
                cognitive_phase: "discovery".to_string(),
                bwm_best: "breadth_recon".to_string(),
                risk_door: "READ_ONLY".to_string(),
                domain: "coding".to_string(),
            },
            ZwickyProfile {
                id: "p2".to_string(),
                cognitive_phase: "execution".to_string(),
                bwm_best: "surgical_execution".to_string(),
                risk_door: "TWO_WAY_DOOR".to_string(),
                domain: "coding".to_string(),
            },
        ];
        let z = score_zwicky_box(&profiles);
        assert_eq!(z.occupied_cells, 2);
        assert_eq!(z.total_profiles, 2);
        assert!(z.coverage_ratio > 0.0 && z.coverage_ratio < 1.0);
        assert_eq!(z.underrepresented_axes.len(), 4);
        assert!(!z.recommended_niches.is_empty());

        let tasks = vec![
            WaveTask {
                task_id: "t1".to_string(),
                agent_id: "scout".to_string(),
                cognitive_phase: "discovery".to_string(),
                write_paths: vec!["a.py".to_string()],
                read_paths: vec![],
                target_id: "m1".to_string(),
                depends_on: vec![],
                model_tier: "flash".to_string(),
            },
            WaveTask {
                task_id: "t2".to_string(),
                agent_id: "patcher".to_string(),
                cognitive_phase: "execution".to_string(),
                write_paths: vec!["a.py".to_string()],
                read_paths: vec![],
                target_id: "m2".to_string(),
                depends_on: vec![],
                model_tier: "standard".to_string(),
            },
            WaveTask {
                task_id: "t3".to_string(),
                agent_id: "tester".to_string(),
                cognitive_phase: "verification".to_string(),
                write_paths: vec!["b.py".to_string()],
                read_paths: vec!["a.py".to_string()],
                target_id: "m2".to_string(),
                depends_on: vec!["t2".to_string()],
                model_tier: "flash".to_string(),
            },
        ];
        let packed = pack_waves(&tasks).unwrap();
        assert!(!packed.cycle_detected);
        assert_eq!(packed.waves, vec![vec!["t1"], vec!["t2"], vec!["t3"]]);
        assert_eq!(packed.max_parallelism, 1);
        assert_eq!(packed.tier_counts["flash"], 2);
        assert_eq!(packed.tier_counts["standard"], 1);
    }
}
