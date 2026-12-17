use std::path::PathBuf;

#[derive(Clone, Debug)]
pub struct Action {
    pub id: &'static str,
    pub title_key: &'static str,
    pub desc_key: &'static str,
    pub script_name: &'static str,
    pub icon_name: &'static str,
    pub needs_root: bool,
}

pub fn scripts_dir() -> PathBuf {
    if let Ok(p) = std::env::var("PAINEL_SCRIPTS_DIR") {
        let pb = PathBuf::from(p);
        if pb.is_dir() {
            return pb;
        }
    }
    if let Ok(exe) = std::env::current_exe() {
        if let Some(prefix) = exe.parent().and_then(|p| p.parent()) {
            let p = prefix.join("share/painel/scripts");
            if p.is_dir() {
                return p;
            }
        }
    }
    let cwd = std::env::current_dir().unwrap_or_else(|_| PathBuf::from("."));
    for cand in [cwd.join("app/scripts"), cwd.join("scripts")] {
        if cand.is_dir() {
            return cand;
        }
    }
    PathBuf::from("/usr/share/painel/scripts")
}

pub fn actions() -> Vec<Action> {
    vec![
        Action {
            id: "wallpaper-engine",
            title_key: "action_wallpaper-engine_title",
            desc_key: "action_wallpaper-engine_desc",
            script_name: "install-wallpaper-engine.sh",
            icon_name: "applications-graphics-symbolic",
            needs_root: false,
        },
        Action {
            id: "sudo-pwfeedback",
            title_key: "action_sudo-pwfeedback_title",
            desc_key: "action_sudo-pwfeedback_desc",
            script_name: "enable-sudo-pwfeedback.sh",
            icon_name: "dialog-password-symbolic",
            needs_root: true,
        },
    ]
}

pub fn script_path(action: &Action) -> PathBuf {
    scripts_dir().join(action.script_name)
}
