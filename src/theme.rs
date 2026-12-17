use adw::prelude::*;
use gtk::gdk;
use adw;
use std::fs;
use std::path::PathBuf;

#[derive(Clone, Debug)]
pub struct SystemColors {
    pub accent: String,
    pub on_accent: String,
    pub error: String,
    pub warning: String,
    pub success: String,
    pub source: String,
    pub dark: bool,
}

impl Default for SystemColors {
    fn default() -> Self {
        Self {
            accent: "#7aa2f7".into(),
            on_accent: "#111111".into(),
            error: "#f7768e".into(),
            warning: "#e0af68".into(),
            success: "#9ece6a".into(),
            source: "GTK".into(),
            dark: true,
        }
    }
}

fn to_hex(rgba: gdk::RGBA) -> String {
    let r = (rgba.red().clamp(0.0, 1.0) * 255.0).round() as u8;
    let g = (rgba.green().clamp(0.0, 1.0) * 255.0).round() as u8;
    let b = (rgba.blue().clamp(0.0, 1.0) * 255.0).round() as u8;
    format!("#{:02x}{:02x}{:02x}", r, g, b)
}

fn contrast_text(color: &str) -> String {
    let c = color.trim_start_matches('#');
    if c.len() != 6 {
        return "#ffffff".into();
    }
    let v = u32::from_str_radix(c, 16).unwrap_or(0);
    let r = ((v >> 16) & 0xFF) as f32;
    let g = ((v >> 8) & 0xFF) as f32;
    let b = (v & 0xFF) as f32;
    let lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0;
    if lum > 0.62 { "#111111".into() } else { "#ffffff".into() }
}

pub fn detect_colors() -> SystemColors {
    let manager = adw::StyleManager::default();
    let dark = manager.is_dark();
    let mut colors = SystemColors { dark, ..SystemColors::default() };

    // Try Adwaita accent
    let accent_rgba = manager.accent_color_rgba();
    let accent = to_hex(accent_rgba);
    // accent_color_rgba always returns something; use it
    if !accent.is_empty() {
        colors.accent = accent.clone();
        colors.on_accent = contrast_text(&accent);
        colors.source = "Adwaita".into();
    }

    // Best-effort Noctalia GTK css
    if let Some(home) = std::env::var_os("HOME") {
        let noctalia_css = PathBuf::from(home).join(".config/gtk-4.0/noctalia.css");
        if let Ok(text) = fs::read_to_string(&noctalia_css) {
            if let Some(v) = extract_define(&text, "accent_color") { colors.accent = v; colors.source = "Noctalia (GTK)".into(); }
            if let Some(v) = extract_define(&text, "accent_fg_color") { colors.on_accent = v; }
            if let Some(v) = extract_define(&text, "error_color") { colors.error = v; }
            if let Some(v) = extract_define(&text, "warning_color") { colors.warning = v; }
            if let Some(v) = extract_define(&text, "success_color") { colors.success = v; }
            // try root vars
            if colors.accent.is_empty() || colors.source == "Adwaita" {
                if let Some(v) = extract_root_var(&text, "--accent") { colors.accent = v; colors.source = "Noctalia (GTK)".into(); }
            }
        }
    }

    if colors.on_accent.is_empty() { colors.on_accent = contrast_text(&colors.accent); }
    colors
}

fn extract_define(text: &str, name: &str) -> Option<String> {
    let needle = format!("@define-color {}", name);
    for line in text.lines() {
        let l = line.trim();
        if let Some(rest) = l.strip_prefix(&needle) {
            let rest = rest.trim();
            let val = rest.trim_end_matches(';').trim().to_string();
            if val.starts_with('#') { return Some(val); }
            // resolve @alias simple case
            if let Some(alias) = val.strip_prefix('@') {
                return extract_define(text, alias);
            }
        }
    }
    None
}

fn extract_root_var(text: &str, name: &str) -> Option<String> {
    for line in text.lines() {
        let l = line.trim();
        if let Some(rest) = l.strip_prefix(name) {
            let rest = rest.trim().trim_start_matches(':').trim();
            let val = rest.trim_end_matches(';').trim();
            if val.starts_with('#') { return Some(val.to_string()); }
        }
    }
    None
}

fn theme_css_path() -> PathBuf {
    if let Ok(p) = std::env::var("PAINEL_THEME_CSS") {
        let pb = PathBuf::from(p);
        if pb.is_file() { return pb; }
    }
    let cwd = std::env::current_dir().unwrap_or_else(|_| PathBuf::from("."));
    for cand in [cwd.join("app/theme.css"), cwd.join("data/theme.css")] {
        if cand.is_file() { return cand; }
    }
    if let Ok(exe) = std::env::current_exe() {
        if let Some(prefix) = exe.parent().and_then(|p| p.parent()) {
            let p = prefix.join("share/painel/app/theme.css");
            if p.is_file() { return p; }
        }
    }
    PathBuf::from("/usr/share/painel/app/theme.css")
}

pub fn load_css() {
    let provider = gtk::CssProvider::new();
    let path = theme_css_path();
    if path.is_file() {
        provider.load_from_path(path.to_string_lossy().as_ref());
    }
    if let Some(display) = gdk::Display::default() {
        gtk::style_context_add_provider_for_display(
            &display,
            &provider,
            gtk::STYLE_PROVIDER_PRIORITY_APPLICATION,
        );
    }
    apply_color_override(&detect_colors());
}

pub fn apply_color_override(colors: &SystemColors) {
    let css = format!(
        ":root {{\n  --panel-accent: {};\n  --panel-accent-fg: {};\n  --panel-error: {};\n  --panel-warning: {};\n  --panel-success: {};\n}}\n",
        colors.accent, colors.on_accent, colors.error, colors.warning, colors.success
    );
    let provider = gtk::CssProvider::new();
    provider.load_from_data(&css);
    if let Some(display) = gdk::Display::default() {
        gtk::style_context_add_provider_for_display(
            &display,
            &provider,
            gtk::STYLE_PROVIDER_PRIORITY_APPLICATION + 1,
        );
    }
}
