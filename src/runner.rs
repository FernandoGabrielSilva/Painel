use std::os::fd::RawFd;
use std::os::unix::io::FromRawFd;
use std::os::unix::process::CommandExt;
use std::path::Path;
use std::process::{Child, Command, Stdio};
use std::sync::{Arc, Mutex};
use std::thread;

pub struct ScriptRunner {
    inner: Arc<Mutex<RunnerInner>>,
}

struct RunnerInner {
    master_fd: Option<RawFd>,
    child: Option<Child>,
}

impl Clone for ScriptRunner {
    fn clone(&self) -> Self {
        Self { inner: self.inner.clone() }
    }
}

impl ScriptRunner {
    pub fn new() -> Self {
        Self { inner: Arc::new(Mutex::new(RunnerInner { master_fd: None, child: None })) }
    }

    pub fn is_running(&self) -> bool {
        let mut g = self.inner.lock().unwrap();
        if let Some(child) = g.child.as_mut() {
            match child.try_wait() {
                Ok(Some(_)) => { g.child = None; false }
                Ok(None) => true,
                Err(_) => { g.child = None; false }
            }
        } else { false }
    }

    pub fn send(&self, text: &str) -> bool {
        let fd = { self.inner.lock().unwrap().master_fd };
        if let Some(fd) = fd {
            let bytes = text.as_bytes();
            unsafe { libc::write(fd, bytes.as_ptr() as *const libc::c_void, bytes.len()) > 0 }
        } else { false }
    }

    pub fn stop(&self) {
        let mut g = self.inner.lock().unwrap();
        if let Some(child) = g.child.as_mut() {
            let pid = child.id() as i32;
            unsafe {
                libc::kill(-pid, libc::SIGTERM);
                libc::kill(pid, libc::SIGTERM);
            }
        }
    }

    pub fn run<F, G>(&self, script: &Path, on_output: F, on_finished: G)
    where
        F: Fn(String) + Send + 'static,
        G: Fn(i32) + Send + 'static,
    {
        if !script.is_file() {
            on_output(format!("ERRO: script não encontrado: {}\n", script.display()));
            on_finished(127);
            return;
        }

        let mut master: RawFd = -1;
        let mut slave: RawFd = -1;
        unsafe {
            let mut winp: libc::winsize = std::mem::zeroed();
            winp.ws_row = 28;
            winp.ws_col = 110;
            if libc::openpty(&mut master, &mut slave, std::ptr::null_mut(), std::ptr::null_mut(), &mut winp) != 0 {
                on_output("ERRO: falha ao criar PTY\n".to_string());
                on_finished(127);
                return;
            }
        }

        let slave_in = unsafe { Stdio::from_raw_fd(libc::dup(slave)) };
        let slave_out = unsafe { Stdio::from_raw_fd(libc::dup(slave)) };
        let slave_err = unsafe { Stdio::from_raw_fd(slave) }; // takes ownership

        let mut cmd = Command::new("bash");
        cmd.arg(script)
            .stdin(slave_in)
            .stdout(slave_out)
            .stderr(slave_err)
            .env("TERM", "xterm-256color");
        unsafe {
            cmd.pre_exec(|| {
                libc::setsid();
                libc::ioctl(0, libc::TIOCSCTTY as _, 0);
                Ok(())
            });
        }

        let child = match cmd.spawn() {
            Ok(c) => c,
            Err(e) => {
                unsafe { libc::close(master); }
                on_output(format!("ERRO: falha ao iniciar: {e}\n"));
                on_finished(127);
                return;
            }
        };

        {
            let mut g = self.inner.lock().unwrap();
            g.master_fd = Some(master);
            g.child = Some(child);
        }

        let inner = self.inner.clone();
        thread::spawn(move || {
            let mut buf = [0u8; 4096];
            loop {
                let n = unsafe { libc::read(master, buf.as_mut_ptr() as *mut libc::c_void, buf.len()) };
                if n <= 0 { break; }
                let text = String::from_utf8_lossy(&buf[..(n as usize)]).to_string();
                on_output(text);
            }
            unsafe { libc::close(master); }
            let code = {
                let mut g = inner.lock().unwrap();
                g.master_fd = None;
                if let Some(mut child) = g.child.take() {
                    child.wait().map(|s| s.code().unwrap_or(1)).unwrap_or(1)
                } else { 1 }
            };
            on_finished(code);
        });
    }
}
