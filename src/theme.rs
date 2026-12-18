use gtk::gdk;
use std::fs;
use std::path::PathBuf;

#[derive(Clone, Debug)]
pub struct SystemColors {
    pub accent: String,
    pub source: String,
}

impl Default for SystemColors {
    fn default() -> Self {
        Self { accent: "#E6A17F".into(), source: "Painel".into() }
    }
}

pub fn detect_colors() -> SystemColors {
    // Keep a stable branded palette; try to pick system accent only for small highlights.
    let mut colors = SystemColors::default();
    // Try Noctalia accent if available (optional)
    if let Some(home) = std::env::var_os("HOME") {
        let noctalia_css = PathBuf::from(home).join(".config/gtk-4.0/noctalia.css");
        if let Ok(text) = fs::read_to_string(&noctalia_css) {
            if let Some(v) = extract_define(&text, "accent_color") {
                if v.starts_with('#') { colors.accent = v; colors.source = "Noctalia".into(); }
            }
        }
    }
    // Prefer the requested design accent by default for consistency.
    if colors.source != "Noctalia" {
        colors.accent = "#E6A17F".into();
    }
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
            if let Some(alias) = val.strip_prefix('@') { return extract_define(text, alias); }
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

fn css_definitions(colors: &SystemColors) -> String {
    let accent = &colors.accent;
    format!(
        "@define-color panel_bg #171311;\n\
@define-color panel_fg #F5EDE7;\n\
@define-color panel_muted #A99A90;\n\
@define-color panel_sidebar_bg #211B18;\n\
@define-color panel_card_bg #29211D;\n\
@define-color panel_card_alt #322720;\n\
@define-color panel_surface #29211D;\n\
@define-color panel_surface_alt #322720;\n\
@define-color panel_border #44362F;\n\
@define-color panel_accent {accent};\n\
@define-color panel_on_accent #1A1412;\n\
@define-color panel_error #E07A6A;\n\
@define-color panel_warning #E6B07A;\n\
@define-color panel_success #8FBF8A;\n\
@define-color panel_view_bg #120F0D;\n\
@define-color panel_view_fg #F5EDE7;\n\
@define-color panel_surface_sunken #1A1614;\n\
@define-color panel_surface_raised #332823;\n\
@define-color panel_hover #3A2D27;\n\
@define-color panel_accent_hover #F0B08F;\n\
@define-color panel_fg_soft #C7B8AE;\n\
@define-color panel_muted_soft #BDAEA4;\n\
@define-color panel_term_fg #F0E8E2;\n\
@define-color panel_term_red #D36A5E;\n\
@define-color panel_term_yellow #D8B06A;\n\
@define-color panel_term_green #7DBA7A;\n\
@define-color panel_warning_bg #3A2E24;\n"
    )
}

pub fn load_css() {
    let colors = detect_colors();
    let static_css = fs::read_to_string(theme_css_path()).unwrap_or_default();
    let css = format!("{}\n{}", css_definitions(&colors), static_css);
    let provider = gtk::CssProvider::new();
    provider.load_from_data(&css);
    if let Some(display) = gdk::Display::default() {
        gtk::style_context_add_provider_for_display(
            &display,
            &provider,
            gtk::STYLE_PROVIDER_PRIORITY_APPLICATION + 100,
        );
    }
}
