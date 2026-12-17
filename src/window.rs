use crate::actions::{self, Action};
use crate::config::{self, Config};
use crate::i18n;
use crate::theme;
use crate::updater;

use adw::prelude::*;
use gtk::{gio, glib};
use libadwaita as adw;
use std::cell::RefCell;
use std::rc::Rc;

pub struct PanelWindow;

#[derive(Clone)]
struct State {
    config: Config,
    lang: String,
    actions: Vec<Action>,
    busy: bool,
}

impl PanelWindow {
    pub fn new(app: &adw::Application) -> adw::ApplicationWindow {
        theme::load_css();

        let config = config::load_config();
        let lang0 = config.language.clone();
        let state = Rc::new(RefCell::new(State {
            config,
            lang: lang0.clone(),
            actions: actions::actions(),
            busy: false,
        }));

        let window = adw::ApplicationWindow::builder()
            .application(app)
            .title(i18n::t(&lang0, "app_title"))
            .default_width(1180)
            .default_height(760)
            .build();

        let header = adw::HeaderBar::new();
        let title = adw::WindowTitle::new(&i18n::t(&lang0, "app_title"), &i18n::t(&lang0, "app_subtitle"));
        header.set_title_widget(Some(&title));

        let toast_overlay = adw::ToastOverlay::new();
        let stack = gtk::Stack::new();
        stack.set_transition_type(gtk::StackTransitionType::SlideLeftRight);
        stack.set_transition_duration(220);

        // shared widgets
        let terminal = vte::Terminal::new();
        terminal.set_vexpand(true);
        terminal.set_hexpand(true);
        let term_scrolled = gtk::ScrolledWindow::builder().child(&terminal).vexpand(true).hexpand(true).min_content_height(320).build();
        let term_title = gtk::Label::builder().label(i18n::t(&lang0, "terminal_idle")).xalign(0.0).css_classes(["panel-card-title"]).build();
        let term_desc = gtk::Label::builder().label(i18n::t(&lang0, "terminal_idle_desc")).xalign(0.0).wrap(true).css_classes(["panel-section-desc"]).build();
        let status_label = gtk::Label::builder().label(i18n::t(&lang0, "status_idle")).xalign(0.0).hexpand(true).css_classes(["panel-status-line"]).build();
        let stop_btn = gtk::Button::builder().label(i18n::t(&lang0, "stop")).sensitive(false).build();
        let clear_btn = gtk::Button::builder().label(i18n::t(&lang0, "clear")).build();
        let update_status = gtk::Label::builder().label(i18n::t(&lang0, "update_not_checked")).xalign(0.0).wrap(true).css_classes(["panel-card-meta"]).build();
        let version_label = gtk::Label::builder().label(i18n::tf(&lang0, "version_label", &[("version", &updater::current_version())])).xalign(0.0).wrap(true).css_classes(["panel-card-meta"]).build();
        let backup_label = gtk::Label::builder().label("").xalign(0.0).wrap(true).visible(false).css_classes(["panel-card-meta"]).build();
        let update_btn = gtk::Button::builder().label(i18n::t(&lang0, "update_now")).sensitive(false).build();
        let check_btn = gtk::Button::builder().label(i18n::t(&lang0, "check_updates")).build();
        let open_backups_btn = gtk::Button::builder().label(i18n::t(&lang0, "open_backups")).build();

        // sidebar
        let sidebar_box = gtk::Box::new(gtk::Orientation::Vertical, 8);
        sidebar_box.set_margin_top(16); sidebar_box.set_margin_bottom(16); sidebar_box.set_margin_start(12); sidebar_box.set_margin_end(12);
        let nav_list = gtk::ListBox::new();
        nav_list.add_css_class("navigation-sidebar");
        for (key, label, icon) in [
            ("overview", i18n::t(&lang0, "nav_overview"), "go-home-symbolic"),
            ("actions", i18n::t(&lang0, "nav_actions"), "system-run-symbolic"),
            ("terminal", i18n::t(&lang0, "nav_terminal"), "utilities-terminal-symbolic"),
            ("settings", i18n::t(&lang0, "nav_settings"), "emblem-system-symbolic"),
            ("about", i18n::t(&lang0, "nav_about"), "help-about-symbolic"),
        ] {
            let row = adw::ActionRow::builder().title(&label).activatable(true).build();
            row.add_prefix(&gtk::Image::from_icon_name(icon));
            row.set_widget_name(key);
            nav_list.append(&row);
        }
        sidebar_box.append(&nav_list);
        let sidebar_page = adw::NavigationPage::builder().title(i18n::t(&lang0, "app_title")).child(&sidebar_box).build();
        let split = adw::NavigationSplitView::new();
        split.set_sidebar(Some(&sidebar_page));

        // pages
        let overview = build_overview(&state, &stack, &terminal, &term_title, &term_desc, &status_label, &stop_btn, &toast_overlay);
        let actions_page = build_actions_page(&state, &stack, &terminal, &term_title, &term_desc, &status_label, &stop_btn, &toast_overlay);
        let terminal_page = build_terminal_page(&state, &term_title, &term_desc, &term_scrolled, &status_label, &stop_btn, &clear_btn);
        let settings_page = build_settings_page(&state, &window, &version_label, &update_status, &check_btn, &update_btn, &open_backups_btn, &backup_label, &toast_overlay);
        let about_page = build_about_page(&state);

        stack.add_named(&overview, Some("overview"));
        stack.add_named(&actions_page, Some("actions"));
        stack.add_named(&terminal_page, Some("terminal"));
        stack.add_named(&settings_page, Some("settings"));
        stack.add_named(&about_page, Some("about"));
        stack.set_visible_child_name("overview");

        {
            let stack_c = stack.clone();
            nav_list.connect_row_activated(move |_, row| {
                if let Some(r) = row.downcast_ref::<adw::ActionRow>() {
                    stack_c.set_visible_child_name(r.widget_name().as_str());
                }
            });
        }
        if let Some(row) = nav_list.row_at_index(0) { nav_list.select_row(Some(&row)); }

        // stop/clear/child-exited handlers once
        {
            let terminal_c = terminal.clone();
            clear_btn.connect_clicked(move |_| { terminal_c.reset(true, true); });
        }
        {
            let term_c = terminal.clone();
            stop_btn.connect_clicked(move |_| {
                // send Ctrl+C to running process
                term_c.feed_child(b"\x03");
            });
        }
        {
            let state_c = state.clone();
            let status_c = status_label.clone();
            let stop_c = stop_btn.clone();
            let toast_c = toast_overlay.clone();
            terminal.connect_child_exited(move |_, status| {
                let lang = state_c.borrow().lang.clone();
                state_c.borrow_mut().busy = false;
                stop_c.set_sensitive(false);
                if status == 0 {
                    status_c.set_label(&i18n::t(&lang, "status_done"));
                    toast_c.add_toast(adw::Toast::new(&i18n::t(&lang, "action_done")));
                } else {
                    status_c.set_label(&i18n::tf(&lang, "status_error_code", &[("code", &status.to_string())]));
                    toast_c.add_toast(adw::Toast::new(&i18n::t(&lang, "action_failed")));
                }
            });
        }

        let content = adw::ToolbarView::new();
        content.add_top_bar(&header);
        toast_overlay.set_child(Some(&stack));
        content.set_content(Some(&toast_overlay));
        let page = adw::NavigationPage::builder().title(i18n::t(&lang0, "app_title")).child(&content).build();
        split.set_content(Some(&page));

        let breakpoint = adw::Breakpoint::new(adw::BreakpointCondition::parse("max-width: 860sp").unwrap());
        breakpoint.add_setter(&split, "collapsed", &true.to_value());
        window.add_breakpoint(breakpoint);
        window.set_content(Some(&split));

        window
    }
}

fn make_scrolled(child: &impl IsA<gtk::Widget>) -> gtk::ScrolledWindow {
    gtk::ScrolledWindow::builder().child(child).vexpand(true).hexpand(true).build()
}

fn action_label(state: &Rc<RefCell<State>>, key: &str) -> String {
    let lang = state.borrow().lang.clone();
    i18n::t(&lang, key)
}

fn lang_of(state: &Rc<RefCell<State>>) -> String {
    state.borrow().lang.clone()
}

fn build_overview(
    state: &Rc<RefCell<State>>,
    stack: &gtk::Stack,
    terminal: &vte::Terminal,
    term_title: &gtk::Label,
    term_desc: &gtk::Label,
    status_label: &gtk::Label,
    stop_btn: &gtk::Button,
    toast_overlay: &adw::ToastOverlay,
) -> gtk::Widget {
    let lang = lang_of(state);
    let box_ = gtk::Box::new(gtk::Orientation::Vertical, 20);
    box_.set_margin_top(24); box_.set_margin_bottom(24); box_.set_margin_start(24); box_.set_margin_end(24);

    let hero = gtk::Box::new(gtk::Orientation::Vertical, 8);
    hero.add_css_class("panel-hero");
    hero.append(&gtk::Label::builder().label(i18n::t(&lang, "overview_title")).xalign(0.0).css_classes(["panel-page-title"]).build());
    hero.append(&gtk::Label::builder().label(i18n::t(&lang, "overview_desc")).xalign(0.0).wrap(true).css_classes(["panel-page-desc"]).build());
    box_.append(&hero);

    let stats = gtk::FlowBox::new();
    stats.set_selection_mode(gtk::SelectionMode::None);
    stats.set_max_children_per_line(3);
    stats.set_min_children_per_line(1);
    stats.set_column_spacing(12); stats.set_row_spacing(12);
    let count = state.borrow().actions.len().to_string();
    for (icon, value, title, desc) in [
        ("system-run-symbolic", count, i18n::t(&lang, "stat_tools"), i18n::t(&lang, "stat_tools_desc")),
        ("utilities-terminal-symbolic", "VTE".to_string(), i18n::t(&lang, "stat_terminal"), i18n::t(&lang, "stat_terminal_desc")),
        ("preferences-color-symbolic", "GTK".to_string(), i18n::t(&lang, "stat_theme"), i18n::t(&lang, "stat_theme_desc")),
    ] {
        let card = gtk::Box::new(gtk::Orientation::Horizontal, 12);
        card.add_css_class("panel-stat-card");
        card.append(&gtk::Image::from_icon_name(icon));
        let vb = gtk::Box::new(gtk::Orientation::Vertical, 2);
        vb.append(&gtk::Label::builder().label(&title).xalign(0.0).css_classes(["panel-card-title"]).build());
        vb.append(&gtk::Label::builder().label(&value).xalign(0.0).css_classes(["panel-stat-value"]).build());
        vb.append(&gtk::Label::builder().label(&desc).xalign(0.0).wrap(true).css_classes(["panel-card-meta"]).build());
        card.append(&vb);
        stats.insert(&card, -1);
    }
    box_.append(&stats);

    box_.append(&gtk::Label::builder().label(i18n::t(&lang, "quick_actions")).xalign(0.0).css_classes(["panel-section-title"]).build());
    let actions_box = gtk::Box::new(gtk::Orientation::Vertical, 12);
    for action in state.borrow().actions.clone() {
        actions_box.append(&build_action_row(&action, state, stack, terminal, term_title, term_desc, status_label, stop_btn, toast_overlay));
    }
    box_.append(&actions_box);

    make_scrolled(&box_).upcast()
}

fn build_action_row(
    action: &Action,
    state: &Rc<RefCell<State>>,
    stack: &gtk::Stack,
    terminal: &vte::Terminal,
    term_title: &gtk::Label,
    term_desc: &gtk::Label,
    status_label: &gtk::Label,
    stop_btn: &gtk::Button,
    toast_overlay: &adw::ToastOverlay,
) -> gtk::Widget {
    let lang = lang_of(state);
    let row = gtk::Box::new(gtk::Orientation::Horizontal, 12);
    row.add_css_class("panel-card");
    let icon = gtk::Image::from_icon_name(action.icon_name);
    icon.set_pixel_size(24);
    row.append(&icon);
    let text = gtk::Box::new(gtk::Orientation::Vertical, 4);
    text.set_hexpand(true);
    text.append(&gtk::Label::builder().label(i18n::t(&lang, action.title_key)).xalign(0.0).wrap(true).css_classes(["panel-card-title"]).build());
    text.append(&gtk::Label::builder().label(i18n::t(&lang, action.desc_key)).xalign(0.0).wrap(true).css_classes(["panel-card-meta"]).build());
    text.append(&gtk::Label::builder().label(if action.needs_root { i18n::t(&lang, "needs_admin") } else { i18n::t(&lang, "local_action_terminal") }).xalign(0.0).css_classes(["panel-pill"]).build());
    row.append(&text);

    let btn = gtk::Button::with_label(&i18n::t(&lang, "run_action"));
    btn.add_css_class("suggested-action");
    btn.set_valign(gtk::Align::Center);
    let action_clone = action.clone();
    let state_c = state.clone();
    let stack_c = stack.clone();
    let terminal_c = terminal.clone();
    let term_title_c = term_title.clone();
    let term_desc_c = term_desc.clone();
    let status_label_c = status_label.clone();
    let stop_btn_c = stop_btn.clone();
    let toast_c = toast_overlay.clone();
    btn.connect_clicked(move |_| {
        run_action(&action_clone, &state_c, &stack_c, &terminal_c, &term_title_c, &term_desc_c, &status_label_c, &stop_btn_c, &toast_c);
    });
    row.append(&btn);
    row.upcast()
}

fn build_actions_page(
    state: &Rc<RefCell<State>>,
    stack: &gtk::Stack,
    terminal: &vte::Terminal,
    term_title: &gtk::Label,
    term_desc: &gtk::Label,
    status_label: &gtk::Label,
    stop_btn: &gtk::Button,
    toast_overlay: &adw::ToastOverlay,
) -> gtk::Widget {
    let lang = lang_of(state);
    let box_ = gtk::Box::new(gtk::Orientation::Vertical, 16);
    box_.set_margin_top(24); box_.set_margin_bottom(24); box_.set_margin_start(24); box_.set_margin_end(24);
    box_.append(&gtk::Label::builder().label(i18n::t(&lang, "actions_title")).xalign(0.0).css_classes(["panel-page-title"]).build());
    box_.append(&gtk::Label::builder().label(i18n::t(&lang, "actions_desc")).xalign(0.0).wrap(true).css_classes(["panel-page-desc"]).build());
    for action in state.borrow().actions.clone() {
        box_.append(&build_action_row(&action, state, stack, terminal, term_title, term_desc, status_label, stop_btn, toast_overlay));
    }
    make_scrolled(&box_).upcast()
}

fn build_terminal_page(
    state: &Rc<RefCell<State>>,
    term_title: &gtk::Label,
    term_desc: &gtk::Label,
    term_scrolled: &gtk::ScrolledWindow,
    status_label: &gtk::Label,
    stop_btn: &gtk::Button,
    clear_btn: &gtk::Button,
) -> gtk::Widget {
    let lang = lang_of(state);
    let box_ = gtk::Box::new(gtk::Orientation::Vertical, 12);
    box_.set_margin_top(24); box_.set_margin_bottom(24); box_.set_margin_start(24); box_.set_margin_end(24);
    box_.append(&gtk::Label::builder().label(i18n::t(&lang, "terminal_title")).xalign(0.0).css_classes(["panel-page-title"]).build());
    box_.append(&gtk::Label::builder().label(i18n::t(&lang, "terminal_page_desc")).xalign(0.0).wrap(true).css_classes(["panel-page-desc"]).build());
    box_.append(term_title);
    box_.append(term_desc);
    let controls = gtk::Box::new(gtk::Orientation::Horizontal, 8);
    controls.append(status_label);
    controls.append(stop_btn);
    controls.append(clear_btn);
    box_.append(&controls);
    box_.append(term_scrolled);
    box_.upcast()
}

fn run_action(
    action: &Action,
    state: &Rc<RefCell<State>>,
    stack: &gtk::Stack,
    terminal: &vte::Terminal,
    term_title: &gtk::Label,
    term_desc: &gtk::Label,
    status_label: &gtk::Label,
    stop_btn: &gtk::Button,
    toast_overlay: &adw::ToastOverlay,
) {
    let lang = lang_of(state);
    if state.borrow().busy {
        toast_overlay.add_toast(adw::Toast::new(&i18n::t(&lang, "action_running")));
        return;
    }
    let script = actions::script_path(action);
    if !script.is_file() {
        let msg = i18n::tf(&lang, "script_not_found", &[("path", &script.to_string_lossy())]);
        status_label.set_label(&msg);
        toast_overlay.add_toast(adw::Toast::new(&msg));
        return;
    }

    state.borrow_mut().busy = true;
    term_title.set_label(&i18n::t(&lang, action.title_key));
    term_desc.set_label(&i18n::t(&lang, action.desc_key));
    status_label.set_label(&i18n::tf(&lang, "running_action", &[("name", &i18n::t(&lang, action.title_key))]));
    stop_btn.set_sensitive(true);
    stack.set_visible_child_name("terminal");
    terminal.reset(true, true);

    let script_s = script.to_string_lossy().to_string();
    let argv = ["bash", script_s.as_str()];
    let envv: Vec<String> = std::env::vars().map(|(k, v)| format!("{k}={v}")).collect();
    let env_refs: Vec<&str> = envv.iter().map(|s| s.as_str()).collect();
    let state_c = state.clone();
    let status_c = status_label.clone();
    let stop_c = stop_btn.clone();
    let toast_c = toast_overlay.clone();

    terminal.spawn_async(
        vte::PtyFlags::DEFAULT,
        None::<&str>,
        &argv,
        &env_refs,
        glib::SpawnFlags::DEFAULT,
        || {},
        -1,
        gio::Cancellable::NONE,
        move |res| {
            let lang = state_c.borrow().lang.clone();
            match res {
                Ok(_pid) => {
                    // pid tracked by vte; stop uses Ctrl+C
                }
                Err(e) => {
                    state_c.borrow_mut().busy = false;
                    stop_c.set_sensitive(false);
                    status_c.set_label(&i18n::tf(&lang, "status_error_code", &[("code", &e.to_string())]));
                    toast_c.add_toast(adw::Toast::new(&i18n::t(&lang, "action_failed")));
                }
            }
        },
    );
}

fn build_settings_page(
    state: &Rc<RefCell<State>>,
    window: &adw::ApplicationWindow,
    version_label: &gtk::Label,
    update_status: &gtk::Label,
    check_btn: &gtk::Button,
    update_btn: &gtk::Button,
    open_backups_btn: &gtk::Button,
    backup_label: &gtk::Label,
    toast_overlay: &adw::ToastOverlay,
) -> gtk::Widget {
    let lang = lang_of(state);
    let box_ = gtk::Box::new(gtk::Orientation::Vertical, 16);
    box_.set_margin_top(24); box_.set_margin_bottom(24); box_.set_margin_start(24); box_.set_margin_end(24);
    box_.append(&gtk::Label::builder().label(i18n::t(&lang, "settings_title")).xalign(0.0).css_classes(["panel-page-title"]).build());
    box_.append(&gtk::Label::builder().label(i18n::t(&lang, "settings_desc")).xalign(0.0).wrap(true).css_classes(["panel-page-desc"]).build());

    // language
    let lang_card = gtk::Box::new(gtk::Orientation::Vertical, 8);
    lang_card.add_css_class("panel-card");
    lang_card.append(&gtk::Label::builder().label(i18n::t(&lang, "language_section")).xalign(0.0).css_classes(["panel-card-title"]).build());
    lang_card.append(&gtk::Label::builder().label(i18n::t(&lang, "language_section_desc")).xalign(0.0).wrap(true).css_classes(["panel-card-meta"]).build());
    let names: Vec<String> = i18n::languages().iter().map(|l| l.name.to_string()).collect();
    let names_ref: Vec<&str> = names.iter().map(|s| s.as_str()).collect();
    let model = gtk::StringList::new(&names_ref);
    let dropdown = gtk::DropDown::builder().model(&model).build();
    dropdown.set_selected(i18n::language_index(&lang));
    {
        let state_c = state.clone();
        let toast_c = toast_overlay.clone();
        dropdown.connect_selected_notify(move |dd| {
            let idx = dd.selected() as usize;
            let langs = i18n::languages();
            if let Some(l) = langs.get(idx) {
                let mut s = state_c.borrow_mut();
                s.lang = l.code.to_string();
                s.config.language = l.code.to_string();
                let _ = config::save_config(&s.config);
                drop(s);
                toast_c.add_toast(adw::Toast::new(&i18n::t(l.code, "language_changed_restart")));
            }
        });
    }
    lang_card.append(&dropdown);
    box_.append(&lang_card);

    // updates
    let upd_card = gtk::Box::new(gtk::Orientation::Vertical, 8);
    upd_card.add_css_class("panel-card");
    upd_card.append(&gtk::Label::builder().label(i18n::t(&lang, "updates_section")).xalign(0.0).css_classes(["panel-card-title"]).build());
    upd_card.append(&gtk::Label::builder().label(i18n::t(&lang, "updates_section_desc")).xalign(0.0).wrap(true).css_classes(["panel-card-meta"]).build());
    upd_card.append(version_label);
    upd_card.append(update_status);
    upd_card.append(backup_label);

    let row = gtk::Box::new(gtk::Orientation::Horizontal, 8);
    row.append(check_btn);
    row.append(update_btn);
    row.append(open_backups_btn);
    upd_card.append(&row);
    box_.append(&upd_card);

    // update handlers
    {
        let state_c = state.clone();
        let status_c = update_status.clone();
        let update_btn_c = update_btn.clone();
        let toast_c = toast_overlay.clone();
        check_btn.connect_clicked(move |_| {
            let lang = state_c.borrow().lang.clone();
            status_c.set_label(&i18n::t(&lang, "checking_updates"));
            update_btn_c.set_sensitive(false);
            let (tx, rx) = async_channel::unbounded::<updater::UpdateCheckResult>();
            std::thread::spawn(move || { let _ = tx.send_blocking(updater::check_for_updates()); });
            let status_cc = status_c.clone();
            let update_btn_cc = update_btn_c.clone();
            let toast_cc = toast_c.clone();
            let state_cc = state_c.clone();
            glib::MainContext::default().spawn_local(async move {
                if let Ok(res) = rx.recv().await {
                    let lang = state_cc.borrow().lang.clone();
                    let msg = if res.error.is_empty() {
                        match res.message_key.as_str() {
                            "update_available" => i18n::t(&lang, "update_available"),
                            "update_available_release" => i18n::tf(&lang, "update_available_release", &[("remote", &res.remote)]),
                            "update_up_to_date" => i18n::tf(&lang, "update_up_to_date", &[("version", &res.local)]),
                            "update_no_remote" => i18n::t(&lang, "update_no_remote"),
                            _ => i18n::t(&lang, &res.message_key),
                        }
                    } else {
                        i18n::tf(&lang, "update_check_failed", &[("error", &res.error)])
                    };
                    status_cc.set_label(&msg);
                    update_btn_cc.set_sensitive(res.supported && res.has_update);
                    if res.has_update { toast_cc.add_toast(adw::Toast::new(&i18n::t(&lang, "update_available"))); }
                }
            });
        });
    }
    {
        let state_c = state.clone();
        let status_c = update_status.clone();
        let backup_c = backup_label.clone();
        let toast_c = toast_overlay.clone();
        let update_btn_c = update_btn.clone();
        update_btn.connect_clicked(move |_| {
            let lang = state_c.borrow().lang.clone();
            status_c.set_label(&i18n::t(&lang, "updating"));
            update_btn_c.set_sensitive(false);
            let (tx, rx) = async_channel::unbounded::<updater::UpdateResult>();
            std::thread::spawn(move || { let _ = tx.send_blocking(updater::perform_update()); });
            let status_cc = status_c.clone();
            let backup_cc = backup_c.clone();
            let toast_cc = toast_c.clone();
            let state_cc = state_c.clone();
            glib::MainContext::default().spawn_local(async move {
                if let Ok(res) = rx.recv().await {
                    let lang = state_cc.borrow().lang.clone();
                    let base = match res.message_key.as_str() {
                        "update_done" => i18n::t(&lang, "update_done"),
                        "update_up_to_date" => i18n::tf(&lang, "update_up_to_date", &[("version", &updater::current_version())]),
                        "backup_failed" => i18n::tf(&lang, "backup_failed", &[("error", &res.error)]),
                        "update_failed" => i18n::tf(&lang, "update_failed", &[("error", &res.error)]),
                        "update_dirty" => i18n::t(&lang, "update_dirty"),
                        "update_no_remote" => i18n::t(&lang, "update_no_remote"),
                        "update_check_failed" => i18n::tf(&lang, "update_check_failed", &[("error", &res.error)]),
                        _ => i18n::t(&lang, &res.message_key),
                    };
                    let mut msg = base;
                    if !res.backup_path.is_empty() {
                        backup_cc.set_label(&i18n::tf(&lang, "backup_created", &[("path", &res.backup_path)]));
                        backup_cc.set_visible(true);
                        msg = format!("{} {}", msg, i18n::t(&lang, "restart_needed"));
                    }
                    status_cc.set_label(&msg);
                    if res.ok { toast_cc.add_toast(adw::Toast::new(&i18n::t(&lang, "update_done"))); }
                    else { toast_cc.add_toast(adw::Toast::new(&i18n::t(&lang, "action_failed"))); }
                }
            });
        });
    }
    {
        let state_c = state.clone();
        let toast_c = toast_overlay.clone();
        open_backups_btn.connect_clicked(move |_| {
            let lang = state_c.borrow().lang.clone();
            if !updater::open_backups_folder() {
                toast_c.add_toast(adw::Toast::new(&i18n::t(&lang, "backups_dir_missing")));
            }
        });
    }

    make_scrolled(&box_).upcast()
}

fn build_about_page(state: &Rc<RefCell<State>>) -> gtk::Widget {
    let lang = lang_of(state);
    let box_ = gtk::Box::new(gtk::Orientation::Vertical, 16);
    box_.set_margin_top(24); box_.set_margin_bottom(24); box_.set_margin_start(24); box_.set_margin_end(24);
    box_.append(&gtk::Label::builder().label(i18n::t(&lang, "about_title")).xalign(0.0).css_classes(["panel-page-title"]).build());
    box_.append(&gtk::Label::builder().label(i18n::t(&lang, "about_desc")).xalign(0.0).wrap(true).css_classes(["panel-page-desc"]).build());

    let card = gtk::Box::new(gtk::Orientation::Vertical, 8);
    card.add_css_class("panel-card");
    card.append(&gtk::Label::builder().label(i18n::t(&lang, "app_title")).xalign(0.0).css_classes(["panel-card-title"]).build());
    card.append(&gtk::Label::builder().label(i18n::tf(&lang, "version_label", &[("version", &updater::current_version())])).xalign(0.0).css_classes(["panel-card-meta"]).build());
    let link = gtk::LinkButton::with_label("https://github.com/FernandoGabrielSilva/Painel", &i18n::t(&lang, "project_page"));
    link.set_halign(gtk::Align::Start);
    card.append(&link);
    box_.append(&card);

    make_scrolled(&box_).upcast()
}
