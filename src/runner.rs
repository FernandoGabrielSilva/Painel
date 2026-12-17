use std::path::Path;

#[derive(Clone, Debug)]
pub struct RunResult {
    pub success: bool,
    pub exit_code: i32,
}

pub fn script_command(script: &Path) -> Vec<String> {
    vec!["bash".to_string(), script.to_string_lossy().to_string()]
}
