use crate::config::backups_dir;
use serde::Deserialize;
use std::fs;
use std::io;
use std::path::{Path, PathBuf};
use std::process::Command;

pub const VERSION: &str = env!("CARGO_PKG_VERSION");
const REPO: &str = "FernandoGabrielSilva/Painel";
const RELEASES_API: &str = "https://api.github.com/repos/FernandoGabrielSilva/Painel/releases/latest";

#[derive(Clone, Debug)]
pub struct UpdateCheckResult {
    pub supported: bool,
    pub has_update: bool,
    pub local: String,
    pub remote: String,
    pub message_key: String,
    pub error: String,
}

#[derive(Clone, Debug)]
pub struct UpdateResult {
    pub ok: bool,
    pub message_key: String,
    pub backup_path: String,
    pub error: String,
}

#[derive(Deserialize)]
struct ReleaseAsset { name: String, browser_download_url: String }
#[derive(Deserialize)]
struct Release { tag_name: Option<String>, assets: Option<Vec<ReleaseAsset>> }

fn version_tuple(v: &str) -> Vec<u32> {
    v.trim().trim_start_matches('v')
        .split('.')
        .map(|p| p.chars().take_while(|c| c.is_ascii_digit()).collect::<String>().parse::<u32>().unwrap_or(0))
        .collect()
}

fn fetch_latest_release() -> Result<Release, String> {
    let resp = ureq::get(RELEASES_API)
        .set("Accept", "application/vnd.github+json")
        .set("User-Agent", "Painel-Updater")
        .timeout(std::time::Duration::from_secs(15))
        .call()
        .map_err(|e| e.to_string())?;
    resp.into_json::<Release>().map_err(|e| e.to_string())
}

fn is_git_repo(root: &Path) -> bool { root.join(".git").exists() }

fn project_root() -> PathBuf {
    // for dev runs; packaged installs won't be git repos
    std::env::current_dir().unwrap_or_else(|_| PathBuf::from("."))
}

pub fn current_version() -> String { VERSION.to_string() }

pub fn check_for_updates() -> UpdateCheckResult {
    let local = current_version();
    let root = project_root();
    if is_git_repo(&root) {
        // git-based check
        let remote = Command::new("git").args(["remote"]).current_dir(&root).output();
        let remote_name = remote.ok().and_then(|o| {
            let s = String::from_utf8_lossy(&o.stdout).to_string();
            let names: Vec<String> = s.lines().map(|l| l.trim().to_string()).filter(|l| !l.is_empty()).collect();
            if names.iter().any(|n| n == "origin") { Some("origin".to_string()) } else { names.first().cloned() }
        });
        let Some(remote_name) = remote_name else {
            return UpdateCheckResult { supported:false, has_update:false, local, remote:String::new(), message_key:"update_no_remote".into(), error:String::new() };
        };
        let _ = Command::new("git").args(["fetch", "--quiet", &remote_name]).current_dir(&root).output();
        let local_rev = Command::new("git").args(["rev-parse","HEAD"]).current_dir(&root).output().ok()
            .map(|o| String::from_utf8_lossy(&o.stdout).trim().to_string()).unwrap_or_default();
        let remote_rev = Command::new("git").args(["rev-parse", &format!("{remote_name}/HEAD")]).current_dir(&root).output().ok()
            .map(|o| String::from_utf8_lossy(&o.stdout).trim().to_string()).unwrap_or_default();
        if local_rev.is_empty() || remote_rev.is_empty() {
            return UpdateCheckResult { supported:true, has_update:false, local, remote:String::new(), message_key:"update_check_failed".into(), error:"não foi possível comparar revisões".into() };
        }
        if local_rev == remote_rev {
            return UpdateCheckResult { supported:true, has_update:false, local, remote: remote_rev.chars().take(8).collect(), message_key:"update_up_to_date".into(), error:String::new() };
        }
        return UpdateCheckResult { supported:true, has_update:true, local, remote: remote_rev.chars().take(8).collect(), message_key:"update_available".into(), error:String::new() };
    }

    match fetch_latest_release() {
        Ok(rel) => {
            let tag = rel.tag_name.unwrap_or_default();
            let latest = tag.trim().trim_start_matches('v').to_string();
            if latest.is_empty() {
                return UpdateCheckResult { supported:false, has_update:false, local, remote:String::new(), message_key:"update_check_failed".into(), error:"release não encontrada".into() };
            }
            if version_tuple(&latest) > version_tuple(&local) {
                UpdateCheckResult { supported:true, has_update:true, local, remote:latest, message_key:"update_available_release".into(), error:String::new() }
            } else {
                UpdateCheckResult { supported:true, has_update:false, local, remote:latest, message_key:"update_up_to_date".into(), error:String::new() }
            }
        }
        Err(e) => UpdateCheckResult { supported:false, has_update:false, local, remote:String::new(), message_key:"update_check_failed".into(), error:e }
    }
}

fn stamp() -> String {
    let now = chrono_free_stamp();
    now
}

fn chrono_free_stamp() -> String {
    // avoid chrono dep; use a simple timestamp from system
    use std::time::{SystemTime, UNIX_EPOCH};
    let secs = SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default().as_secs();
    format!("{}", secs)
}

pub fn cleanup_old_backups(keep: Option<&Path>) {
    let dest = backups_dir();
    let Ok(entries) = fs::read_dir(&dest) else { return; };
    for e in entries.flatten() {
        let p = e.path();
        if keep.is_some_and(|k| k == p) { continue; }
        let _ = if p.is_dir() { fs::remove_dir_all(&p) } else { fs::remove_file(&p) };
    }
}

fn download_file(url: &str, dest: &Path) -> Result<(), String> {
    let resp = ureq::get(url).set("User-Agent", "Painel-Updater")
        .timeout(std::time::Duration::from_secs(120))
        .call().map_err(|e| e.to_string())?;
    let mut reader = resp.into_reader();
    let mut file = fs::File::create(dest).map_err(|e| e.to_string())?;
    io::copy(&mut reader, &mut file).map_err(|e| e.to_string())?;
    Ok(())
}

fn find_asset(rel: &Release, name: &str) -> Option<String> {
    rel.assets.as_ref()?.iter().find(|a| a.name == name).map(|a| a.browser_download_url.clone())
}

fn is_appimage() -> bool { std::env::var_os("APPIMAGE").is_some() }
fn appimage_path() -> Option<PathBuf> {
    std::env::var_os("APPIMAGE").map(PathBuf::from).filter(|p| p.exists())
}

fn run_root(argv: &[&str]) -> Result<(), String> {
    let mut cmds: Vec<Vec<String>> = Vec::new();
    if which("pkexec") { cmds.push(std::iter::once("pkexec".into()).chain(argv.iter().map(|s| s.to_string())).collect()); }
    if which("sudo") { cmds.push(std::iter::once("sudo".into()).chain(argv.iter().map(|s| s.to_string())).collect()); }
    cmds.push(argv.iter().map(|s| s.to_string()).collect());
    let mut last_err = "nenhum método de elevação disponível".to_string();
    for cmd in cmds {
        let out = Command::new(&cmd[0]).args(&cmd[1..]).output();
        match out {
            Ok(o) if o.status.success() => return Ok(()),
            Ok(o) => { last_err = String::from_utf8_lossy(&o.stderr).trim().to_string(); if last_err.is_empty() { last_err = String::from_utf8_lossy(&o.stdout).trim().to_string(); } }
            Err(e) => last_err = e.to_string(),
        }
    }
    Err(last_err)
}

fn which(cmd: &str) -> bool {
    std::env::var_os("PATH").map(|p| std::env::split_paths(&p).any(|d| d.join(cmd).is_file())).unwrap_or(false)
}

fn can_write(path: &Path) -> bool {
    let target = if path.exists() { path.to_path_buf() } else { path.parent().unwrap_or(path).to_path_buf() };
    // simple probe
    let test = target.join(".painel-write-test");
    if fs::write(&test, b"").is_ok() { let _ = fs::remove_file(&test); return true; }
    false
}

fn copy_dir_contents(src: &Path, dst: &Path) -> Result<(), String> {
    fs::create_dir_all(dst).map_err(|e| e.to_string())?;
    if can_write(dst) {
        for entry in fs::read_dir(src).map_err(|e| e.to_string())? {
            let entry = entry.map_err(|e| e.to_string())?;
            let s = entry.path();
            let d = dst.join(entry.file_name());
            if s.is_dir() {
                if d.exists() && !d.is_dir() { let _ = fs::remove_file(&d); }
                if d.is_dir() { fs::remove_dir_all(&d).map_err(|e| e.to_string())?; }
                copy_dir_recursive(&s, &d)?;
            } else {
                fs::copy(&s, &d).map_err(|e| e.to_string())?;
            }
        }
        Ok(())
    } else {
        let script = format!("set -eu\nsrc={:?}\ndst={:?}\nmkdir -p \"$dst\"\ncp -a \"$src\"/. \"$dst\"/\n", src.to_string_lossy(), dst.to_string_lossy());
        run_root(&["bash","-c",&script])
    }
}

fn copy_dir_recursive(src: &Path, dst: &Path) -> Result<(), String> {
    fs::create_dir_all(dst).map_err(|e| e.to_string())?;
    for entry in fs::read_dir(src).map_err(|e| e.to_string())? {
        let entry = entry.map_err(|e| e.to_string())?;
        let s = entry.path();
        let d = dst.join(entry.file_name());
        if s.is_dir() { copy_dir_recursive(&s, &d)?; } else { fs::copy(&s, &d).map_err(|e| e.to_string())?; }
    }
    Ok(())
}

fn create_backup(root: &Path) -> Result<PathBuf, String> {
    let dir = backups_dir();
    fs::create_dir_all(&dir).map_err(|e| e.to_string())?;
    let backup = dir.join(format!("painel-backup-{}.tar.gz", stamp()));
    let file = fs::File::create(&backup).map_err(|e| e.to_string())?;
    let enc = flate2::write::GzEncoder::new(file, flate2::Compression::default());
    let mut tar = tar::Builder::new(enc);
    let name = backup.file_stem().and_then(|s| s.to_str()).unwrap_or("painel-backup").replace(".tar","");
    // add files manually to skip __pycache__ / target / .git
    add_dir_filtered(&mut tar, root, root, &name)?;
    let enc = tar.into_inner().map_err(|e| e.to_string())?;
    enc.finish().map_err(|e| e.to_string())?;
    Ok(backup)
}

fn add_dir_filtered<W: std::io::Write>(tar: &mut tar::Builder<W>, base: &Path, dir: &Path, prefix: &str) -> Result<(), String> {
    for entry in fs::read_dir(dir).map_err(|e| e.to_string())? {
        let entry = entry.map_err(|e| e.to_string())?;
        let path = entry.path();
        let rel = path.strip_prefix(base).unwrap_or(&path);
        let rel_str = rel.to_string_lossy();
        if rel_str.starts_with(".git") || rel_str.starts_with("target") || rel_str.contains("__pycache__") { continue; }
        let name_in_tar = format!("{}/{}", prefix, rel_str);
        if path.is_dir() {
            tar.append_dir(&name_in_tar, &path).map_err(|e| e.to_string())?;
            add_dir_filtered(tar, base, &path, prefix)?;
        } else {
            tar.append_path_with_name(&path, &name_in_tar).map_err(|e| e.to_string())?;
        }
    }
    Ok(())
}

fn extract_tar_gz(archive: &Path, dest: &Path) -> Result<(), String> {
    let file = fs::File::open(archive).map_err(|e| e.to_string())?;
    let dec = flate2::read::GzDecoder::new(file);
    let mut ar = tar::Archive::new(dec);
    ar.unpack(dest).map_err(|e| e.to_string())?;
    Ok(())
}

pub fn perform_update() -> UpdateResult {
    let root = project_root();
    if !is_git_repo(&root) {
        let rel = match fetch_latest_release() { Ok(r) => r, Err(e) => return UpdateResult { ok:false, message_key:"update_check_failed".into(), backup_path:String::new(), error:e } };
        let latest = rel.tag_name.clone().unwrap_or_default().trim().trim_start_matches('v').to_string();
        if latest.is_empty() { return UpdateResult { ok:false, message_key:"update_check_failed".into(), backup_path:String::new(), error:"release não encontrada".into() }; }
        if version_tuple(&latest) <= version_tuple(VERSION) {
            return UpdateResult { ok:true, message_key:"update_up_to_date".into(), backup_path:String::new(), error:String::new() };
        }
        // AppImage
        if is_appimage() {
            if let Some(appimg) = appimage_path() {
                let asset_name = format!("Painel-{}-x86_64.AppImage", latest);
                let Some(url) = find_asset(&rel, &asset_name) else {
                    return UpdateResult { ok:false, message_key:"update_failed".into(), backup_path:String::new(), error: format!("asset não encontrado: {asset_name}") };
                };
                let backup = backups_dir().join(format!("painel-appimage-backup-{}", stamp()));
                if let Err(e) = fs::create_dir_all(backups_dir()) { return UpdateResult { ok:false, message_key:"update_failed".into(), backup_path:String::new(), error:e.to_string() }; }
                if let Err(e) = fs::copy(&appimg, &backup) { return UpdateResult { ok:false, message_key:"update_failed".into(), backup_path:String::new(), error:e.to_string() }; }
                let tmp = appimg.with_extension("AppImage.new");
                if let Err(e) = download_file(&url, &tmp) { let _ = fs::remove_file(&tmp); return UpdateResult { ok:false, message_key:"update_failed".into(), backup_path: backup.to_string_lossy().to_string(), error:e }; }
                #[cfg(unix)]
                {
                    use std::os::unix::fs::PermissionsExt;
                    let _ = fs::set_permissions(&tmp, fs::Permissions::from_mode(0o755));
                }
                if let Err(e) = fs::rename(&tmp, &appimg) { return UpdateResult { ok:false, message_key:"update_failed".into(), backup_path: backup.to_string_lossy().to_string(), error:e.to_string() }; }
                cleanup_old_backups(Some(&backup));
                return UpdateResult { ok:true, message_key:"update_done".into(), backup_path: backup.to_string_lossy().to_string(), error:String::new() };
            }
        }
        // Source/dir install
        let tag = rel.tag_name.clone().unwrap_or_else(|| format!("v{latest}"));
        let asset_name = format!("painel-{}-source.tar.gz", tag);
        let url = find_asset(&rel, &asset_name).or_else(|| find_asset(&rel, &format!("painel-{}-linux-generic.tar.gz", tag)));
        let Some(url) = url else {
            return UpdateResult { ok:false, message_key:"update_failed".into(), backup_path:String::new(), error: format!("asset não encontrado: {asset_name}") };
        };
        let backup = match create_backup(&root) { Ok(p) => p, Err(e) => return UpdateResult { ok:false, message_key:"backup_failed".into(), backup_path:String::new(), error:e } };
        let tmpdir = std::env::temp_dir().join(format!("painel-update-{}", stamp()));
        let _ = fs::create_dir_all(&tmpdir);
        let archive = tmpdir.join(&asset_name);
        if let Err(e) = download_file(&url, &archive) { let _ = fs::remove_dir_all(&tmpdir); return UpdateResult { ok:false, message_key:"update_failed".into(), backup_path: backup.to_string_lossy().to_string(), error:e }; }
        let extract_dir = tmpdir.join("extract");
        let _ = fs::create_dir_all(&extract_dir);
        if let Err(e) = extract_tar_gz(&archive, &extract_dir) { let _ = fs::remove_dir_all(&tmpdir); return UpdateResult { ok:false, message_key:"update_failed".into(), backup_path: backup.to_string_lossy().to_string(), error:e }; }
        let src = fs::read_dir(&extract_dir).ok().and_then(|mut it| it.flatten().find(|e| e.path().is_dir()).map(|e| e.path()));
        let Some(src) = src else { let _ = fs::remove_dir_all(&tmpdir); return UpdateResult { ok:false, message_key:"update_failed".into(), backup_path: backup.to_string_lossy().to_string(), error:"pacote de atualização vazio".into() }; };
        if let Err(e) = copy_dir_contents(&src, &root) { let _ = fs::remove_dir_all(&tmpdir); return UpdateResult { ok:false, message_key:"update_failed".into(), backup_path: backup.to_string_lossy().to_string(), error:e }; }
        let _ = fs::remove_dir_all(&tmpdir);
        cleanup_old_backups(Some(&backup));
        return UpdateResult { ok:true, message_key:"update_done".into(), backup_path: backup.to_string_lossy().to_string(), error:String::new() };
    }

    // git path
    let remote = Command::new("git").args(["remote"]).current_dir(&root).output().ok().and_then(|o| {
        let s = String::from_utf8_lossy(&o.stdout).to_string();
        let names: Vec<String> = s.lines().map(|l| l.trim().to_string()).filter(|l| !l.is_empty()).collect();
        if names.iter().any(|n| n == "origin") { Some("origin".to_string()) } else { names.first().cloned() }
    });
    let Some(remote) = remote else { return UpdateResult { ok:false, message_key:"update_no_remote".into(), backup_path:String::new(), error:String::new() }; };
    let status = Command::new("git").args(["status","--porcelain","--untracked-files=no"]).current_dir(&root).output();
    if status.map(|o| !String::from_utf8_lossy(&o.stdout).trim().is_empty()).unwrap_or(false) {
        return UpdateResult { ok:false, message_key:"update_dirty".into(), backup_path:String::new(), error:String::new() };
    }
    let backup = match create_backup(&root) { Ok(p) => p, Err(e) => return UpdateResult { ok:false, message_key:"backup_failed".into(), backup_path:String::new(), error:e } };
    let pull = Command::new("git").args(["pull","--ff-only",&remote]).current_dir(&root).output();
    match pull {
        Ok(o) if o.status.success() => { cleanup_old_backups(Some(&backup)); UpdateResult { ok:true, message_key:"update_done".into(), backup_path: backup.to_string_lossy().to_string(), error:String::new() } }
        Ok(o) => {
            let err = String::from_utf8_lossy(&o.stderr).trim().to_string();
            UpdateResult { ok:false, message_key:"update_failed".into(), backup_path: backup.to_string_lossy().to_string(), error: if err.is_empty(){String::from_utf8_lossy(&o.stdout).trim().to_string()} else {err} }
        }
        Err(e) => UpdateResult { ok:false, message_key:"update_failed".into(), backup_path: backup.to_string_lossy().to_string(), error:e.to_string() }
    }
}

pub fn open_backups_folder() -> bool {
    let dir = backups_dir();
    if !dir.exists() { return false; }
    Command::new("xdg-open").arg(&dir).spawn().is_ok()
}
