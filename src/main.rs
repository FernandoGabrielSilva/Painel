mod actions;
mod config;
mod i18n;
mod runner;
mod theme;
mod updater;
mod window;

use adw::prelude::*;
use adw;

const APP_ID: &str = "com.github.FernandoGabrielSilva.Painel";

fn main() -> glib::ExitCode {
    let app = adw::Application::builder().application_id(APP_ID).build();
    app.connect_activate(|app| {
        let win = window::PanelWindow::new(app);
        win.present();
    });
    app.run()
}
