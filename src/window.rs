use crate::actions::{self, Action};
use crate::config::{self, Config};
use crate::i18n;
use crate::runner::ScriptRunner;
use crate::theme;
use crate::updater;

use adw::prelude::*;
use gtk::prelude::*;
use gtk::glib;
use std::cell::RefCell;
use std::rc::Rc;

pub struct PanelWindow;

#[derive(Clone)]
struct State {
    config: Config,
    lang: String,
    actions: Vec<Action>,
}

fn lang_of(state: &Rc<RefCell<State>>) -> String { state.borrow().lang.clone() }

fn make_scrolled(child: &impl IsA<gtk::Widget>) -> gtk::ScrolledWindow {
    gtk::ScrolledWindow::builder().child(child).vexpand(true).hexpand(true).build()
}

fn append_output(buffer: &gtk::TextBuffer, text: &str) {
    let mut end = buffer.end_iter();
    buffer.insert(&mut end, text);
}

fn scroll_to_end(scrolled: &gtk::ScrolledWindow) {
    let adj = scrolled.vadjustment();
    adj.set_value((adj.upper() - adj.page_size()).max(0.0));
}

fn clear_css_classes(label: &gtk::Label) {
    for c in ["panel-status-line-running", "panel-status-line-ok", "panel-status-line-error"] {
        label.remove_css_class(c);
    }
}

impl PanelWindow {
    pub fn new(app: &adw::Application) -> adw::ApplicationWindow {
        theme::load_css();

        let config = config::load_config();
        let lang0 = config.language.clone();
        let state = Rc::new(RefCell::new(State { config, lang: lang0.clone(), actions: actions::actions() }));
        let runner = ScriptRunner::new();

        let window = adw::ApplicationWindow::builder()
            .application(app)
            .title(i18n::t(&lang0, "app_title"))
            .default_width(1180)
            .default_height(760)
            .build();
        window.add_css_class("panel-window");

        let header = adw::HeaderBar::new();
        header.add_css_class("panel-header");
        let title = adw::WindowTitle::new(&i18n::t(&lang0, "app_title"), &i18n::t(&lang0, "app_subtitle"));
        header.set_title_widget(Some(&title));

        let toast_overlay = adw::ToastOverlay::new();
        let stack = gtk::Stack::new();
        stack.set_transition_type(gtk::StackTransitionType::SlideLeftRight);
        stack.set_transition_duration(220);

        // Terminal widgets
        let term_title = gtk::Label::builder().label(i18n::t(&lang0, "terminal_idle")).xalign(0.0).css_classes(["panel-card-title"]).build();
        let term_desc = gtk::Label::builder().label(i18n::t(&lang0, "terminal_idle_desc")).xalign(0.0).wrap(true).css_classes(["panel-section-desc"]).build();
        let status_label = gtk::Label::builder().label(i18n::t(&lang0, "status_idle")).xalign(0.0).hexpand(true).css_classes(["panel-status-line"]).build();
        let stop_btn = gtk::Button::builder().icon_name("process-stop-symbolic").tooltip_text(i18n::t(&lang0, "stop_execution")).sensitive(false).build();
        stop_btn.add_css_class("flat");
        let clear_btn = gtk::Button::builder().icon_name("edit-clear-symbolic").tooltip_text(i18n::t(&lang0, "clear_output")).build();
        clear_btn.add_css_class("flat");
        let copy_btn = gtk::Button::builder().icon_name("edit-copy-symbolic").tooltip_text(i18n::t(&lang0, "copy_output")).build();
        copy_btn.add_css_class("flat");
        let send_btn = gtk::Button::builder().label(i18n::t(&lang0, "send")).sensitive(false).build();
        send_btn.add_css_class("suggested-action");
        let entry = gtk::Entry::builder().hexpand(true).placeholder_text(i18n::t(&lang0, "terminal_placeholder_idle")).sensitive(false).build();
        entry.add_css_class("panel-entry");

        let text_view = gtk::TextView::builder().editable(false).monospace(true).wrap_mode(gtk::WrapMode::Char).vexpand(true).hexpand(true).build();
        text_view.add_css_class("panel-terminal-view");
        let buffer = text_view.buffer();
        buffer.set_text(&i18n::t(&lang0, "terminal_ready"));
        let term_scrolled = gtk::ScrolledWindow::builder().child(&text_view).vexpand(true).hexpand(true).min_content_height(420).build();
        term_scrolled.add_css_class("panel-terminal-scroll");
        term_scrolled.set_policy(gtk::PolicyType::Automatic, gtk::PolicyType::Automatic);

        let update_status = gtk::Label::builder().label(i18n::t(&lang0, "update_not_checked")).xalign(0.0).wrap(true).css_classes(["panel-card-meta"]).build();
        let version_label = gtk::Label::builder().label(i18n::tf(&lang0, "version_label", &[("version", &updater::current_version())])).xalign(0.0).wrap(true).css_classes(["panel-card-meta"]).build();
        let backup_label = gtk::Label::builder().label("").xalign(0.0).wrap(true).visible(false).css_classes(["panel-card-meta"]).build();
        let update_btn = gtk::Button::builder().label(i18n::t(&lang0, "update_now")).sensitive(false).build();
        let check_btn = gtk::Button::builder().label(i18n::t(&lang0, "check_updates")).build();
        let open_backups_btn = gtk::Button::builder().label(i18n::t(&lang0, "open_backups")).build();

        // Sidebar
        let sidebar = gtk::Box::new(gtk::Orientation::Vertical, 0);
        sidebar.add_css_class("panel-sidebar");
        let brand = gtk::Box::new(gtk::Orientation::Horizontal, 8);
        brand.set_margin_start(12); brand.set_margin_end(12); brand.set_margin_top(18); brand.set_margin_bottom(14);
        let logo = gtk::Box::new(gtk::Orientation::Vertical, 0);
        logo.add_css_class("panel-logo");
        logo.set_valign(gtk::Align::Center);
        logo.append(&gtk::Image::from_icon_name("applications-system-symbolic"));
        let brand_text = gtk::Box::new(gtk::Orientation::Vertical, 2);
        brand_text.set_valign(gtk::Align::Center);
        brand_text.append(&gtk::Label::builder().label("PAINEL").xalign(0.0).ellipsize(gtk::pango::EllipsizeMode::End).css_classes(["panel-brand"]).build());
        brand_text.append(&gtk::Label::builder().label("SYSTEM TOOLS").xalign(0.0).ellipsize(gtk::pango::EllipsizeMode::End).css_classes(["panel-brand-sub"]).build());
        brand.append(&logo); brand.append(&brand_text);
        sidebar.append(&brand);

        let sep = gtk::Separator::new(gtk::Orientation::Horizontal);
        sep.set_margin_start(12); sep.set_margin_end(12); sep.set_margin_bottom(12);
        sidebar.append(&sep);
        sidebar.append(&gtk::Label::builder().label(i18n::t(&lang0, "main_menu")).xalign(0.0).margin_start(14).margin_bottom(6).css_classes(["panel-side-label"]).build());

        let nav_box = gtk::Box::new(gtk::Orientation::Vertical, 4);
        nav_box.set_margin_start(8); nav_box.set_margin_end(8);
        let mut nav_buttons: Vec<(String, gtk::Button)> = vec![];
        for (key, label, icon) in [
            ("overview", i18n::t(&lang0, "nav_overview"), "go-home-symbolic"),
            ("actions", i18n::t(&lang0, "nav_actions"), "system-run-symbolic"),
            ("terminal", i18n::t(&lang0, "nav_terminal"), "utilities-terminal-symbolic"),
            ("settings", i18n::t(&lang0, "nav_settings"), "emblem-system-symbolic"),
            ("about", i18n::t(&lang0, "nav_about"), "help-about-symbolic"),
        ] {
            let btn = gtk::Button::new();
            btn.add_css_class("panel-nav");
            let inner = gtk::Box::new(gtk::Orientation::Horizontal, 8);
            inner.set_margin_start(10); inner.set_margin_end(8); inner.set_margin_top(8); inner.set_margin_bottom(8);
            let ic = gtk::Image::from_icon_name(icon);
            ic.add_css_class("panel-nav-icon");
            let lb = gtk::Label::builder().label(&label).xalign(0.0).hexpand(true).ellipsize(gtk::pango::EllipsizeMode::End).css_classes(["panel-nav-label"]).build();
            inner.append(&ic); inner.append(&lb);
            btn.set_child(Some(&inner));
            nav_box.append(&btn);
            nav_buttons.push((key.to_string(), btn));
        }
        sidebar.append(&nav_box);

        // side card
        let spacer = gtk::Box::new(gtk::Orientation::Vertical, 0);
        spacer.set_vexpand(true);
        sidebar.append(&spacer);
        let side_card = gtk::Box::new(gtk::Orientation::Vertical, 10);
        side_card.add_css_class("panel-side-card");
        side_card.set_margin_start(10); side_card.set_margin_end(10); side_card.set_margin_bottom(12);
        let side_top = gtk::Box::new(gtk::Orientation::Horizontal, 8);
        let dot = gtk::Box::new(gtk::Orientation::Vertical, 0);
        dot.add_css_class("panel-online-dot");
        dot.set_valign(gtk::Align::Start);
        let side_text = gtk::Box::new(gtk::Orientation::Vertical, 4);
        side_text.append(&gtk::Label::builder().label(i18n::t(&lang0, "system_ready")).xalign(0.0).wrap(true).css_classes(["panel-online-label"]).build());
        let theme_label = gtk::Label::builder().label(i18n::t(&lang0, "theme_detecting")).xalign(0.0).wrap(true).css_classes(["panel-theme-meta"]).build();
        side_text.append(&theme_label);
        side_top.append(&dot); side_top.append(&side_text);
        side_card.append(&side_top);
        let side_buttons = gtk::Box::new(gtk::Orientation::Horizontal, 8);
        side_buttons.set_homogeneous(true);
        let side_actions_btn = gtk::Button::from_icon_name("system-run-symbolic");
        side_actions_btn.set_tooltip_text(Some(&i18n::t(&lang0, "nav_actions")));
        side_actions_btn.add_css_class("flat");
        side_actions_btn.add_css_class("panel-side-quick");
        let side_term_btn = gtk::Button::from_icon_name("utilities-terminal-symbolic");
        side_term_btn.set_tooltip_text(Some(&i18n::t(&lang0, "nav_terminal")));
        side_term_btn.add_css_class("flat");
        side_term_btn.add_css_class("panel-side-quick");
        side_buttons.append(&side_actions_btn); side_buttons.append(&side_term_btn);
        side_card.append(&side_buttons);
        sidebar.append(&side_card);

        let sidebar_scroll = gtk::ScrolledWindow::builder().child(&sidebar).hscrollbar_policy(gtk::PolicyType::Never).min_content_width(168).build();
        sidebar_scroll.add_css_class("panel-sidebar-scroll");
        sidebar_scroll.set_width_request(168);
        sidebar_scroll.set_hexpand(false);

        // pages
        let overview = build_overview(&state, &stack, &runner, &term_title, &term_desc, &status_label, &stop_btn, &entry, &send_btn, &buffer, &term_scrolled, &toast_overlay);
        let actions_page = build_actions_page(&state, &stack, &runner, &term_title, &term_desc, &status_label, &stop_btn, &entry, &send_btn, &buffer, &term_scrolled, &toast_overlay);
        let terminal_page = build_terminal_page(&state, &term_title, &term_desc, &term_scrolled, &status_label, &stop_btn, &clear_btn, &copy_btn, &entry, &send_btn);
        let settings_page = build_settings_page(&state, &version_label, &update_status, &check_btn, &update_btn, &open_backups_btn, &backup_label, &toast_overlay);
        let about_page = build_about_page(&state);

        stack.add_named(&overview, Some("overview"));
        stack.add_named(&actions_page, Some("actions"));
        stack.add_named(&terminal_page, Some("terminal"));
        stack.add_named(&settings_page, Some("settings"));
        stack.add_named(&about_page, Some("about"));
        stack.set_visible_child_name("overview");

        // nav wiring
        let nav_buttons_rc = Rc::new(nav_buttons);
        fn set_active_nav(nav_buttons: &[(String, gtk::Button)], key: &str) {
            for (k, b) in nav_buttons {
                if k == key { b.add_css_class("panel-nav-active"); } else { b.remove_css_class("panel-nav-active"); }
            }
        }
        set_active_nav(&nav_buttons_rc, "overview");
        for (key, btn) in nav_buttons_rc.iter() {
            let stack_c = stack.clone();
            let navs = nav_buttons_rc.clone();
            let key_c = key.clone();
            btn.connect_clicked(move |_| {
                stack_c.set_visible_child_name(&key_c);
                set_active_nav(&navs, &key_c);
            });
        }
        {
            let stack_c = stack.clone(); let navs = nav_buttons_rc.clone();
            side_actions_btn.connect_clicked(move |_| { stack_c.set_visible_child_name("actions"); set_active_nav(&navs, "actions"); });
        }
        {
            let stack_c = stack.clone(); let navs = nav_buttons_rc.clone();
            side_term_btn.connect_clicked(move |_| { stack_c.set_visible_child_name("terminal"); set_active_nav(&navs, "terminal"); });
        }

        // clear / copy / stop / send
        {
            let buffer_c = buffer.clone(); let state_c = state.clone();
            clear_btn.connect_clicked(move |_| { let lang = state_c.borrow().lang.clone(); buffer_c.set_text(&i18n::t(&lang, "terminal_ready")); });
        }
        {
            let buffer_c = buffer.clone(); let toast_c = toast_overlay.clone(); let state_c = state.clone();
            copy_btn.connect_clicked(move |_| {
                let start = buffer_c.start_iter(); let end = buffer_c.end_iter();
                let text = buffer_c.text(&start, &end, false).to_string();
                if let Some(display) = gtk::gdk::Display::default() { display.clipboard().set_text(&text); }
                let lang = state_c.borrow().lang.clone();
                toast_c.add_toast(adw::Toast::new(&i18n::t(&lang, "copied")));
            });
        }
        {
            let runner_c = runner.clone();
            stop_btn.connect_clicked(move |_| { runner_c.stop(); });
        }
        {
            let runner_c = runner.clone(); let entry_c = entry.clone();
            send_btn.connect_clicked(move |_| { let text = entry_c.text().to_string(); if !text.is_empty() { let _ = runner_c.send(&format!("{text}\n")); entry_c.set_text(""); } });
        }
        {
            let runner_c = runner.clone(); let entry_c = entry.clone();
            entry.connect_activate(move |_| { let text = entry_c.text().to_string(); if !text.is_empty() { let _ = runner_c.send(&format!("{text}\n")); entry_c.set_text(""); } });
        }

        // status bar
        let status_bar = gtk::Box::new(gtk::Orientation::Horizontal, 10);
        status_bar.add_css_class("panel-statusbar");
        status_bar.set_margin_start(12); status_bar.set_margin_end(12); status_bar.set_margin_bottom(10); status_bar.set_margin_top(0);
        let status_icon = gtk::Image::from_icon_name("emblem-ok-symbolic");
        let status_bar_label = gtk::Label::builder().label(i18n::t(&lang0, "ready")).xalign(0.0).hexpand(true).build();
        status_bar_label.add_css_class("dim-label");
        let mode_pill = gtk::Label::builder().label(i18n::t(&lang0, "mode_idle")).css_classes(["panel-mode"]).build();
        status_bar.append(&status_icon);
        status_bar.append(&status_bar_label);
        status_bar.append(&mode_pill);

        toast_overlay.set_child(Some(&stack));
        toast_overlay.set_vexpand(true);
        toast_overlay.set_hexpand(true);

        let content = gtk::Box::new(gtk::Orientation::Vertical, 0);
        content.set_vexpand(true);
        content.set_hexpand(true);
        content.append(&header);
        content.append(&toast_overlay);
        content.append(&status_bar);

        let main_box = gtk::Box::new(gtk::Orientation::Horizontal, 0);
        main_box.append(&sidebar_scroll);
        main_box.append(&gtk::Separator::new(gtk::Orientation::Vertical));
        let content_box = gtk::Box::new(gtk::Orientation::Vertical, 0);
        content_box.set_hexpand(true);
        content_box.append(&content);
        main_box.append(&content_box);

        window.set_content(Some(&main_box));

        window
    }
}

fn page_box() -> gtk::Box {
    let b = gtk::Box::new(gtk::Orientation::Vertical, 24);
    b.set_margin_top(32); b.set_margin_bottom(40); b.set_margin_start(32); b.set_margin_end(32);
    b
}

fn build_overview(
    state: &Rc<RefCell<State>>,
    stack: &gtk::Stack,
    runner: &ScriptRunner,
    term_title: &gtk::Label,
    term_desc: &gtk::Label,
    status_label: &gtk::Label,
    stop_btn: &gtk::Button,
    entry: &gtk::Entry,
    send_btn: &gtk::Button,
    buffer: &gtk::TextBuffer,
    term_scrolled: &gtk::ScrolledWindow,
    toast_overlay: &adw::ToastOverlay,
) -> gtk::Widget {
    let lang = lang_of(state);
    let content = page_box();

    // hero
    let hero = gtk::Box::new(gtk::Orientation::Horizontal, 24);
    hero.add_css_class("panel-hero");
    let hero_text = gtk::Box::new(gtk::Orientation::Vertical, 10);
    hero_text.set_hexpand(true); hero_text.set_valign(gtk::Align::Center);
    hero_text.append(&gtk::Label::builder().label(i18n::t(&lang, "eyebrow")).xalign(0.0).css_classes(["panel-eyebrow"]).build());
    hero_text.append(&gtk::Label::builder().label(i18n::t(&lang, "hero_title")).xalign(0.0).wrap(true).css_classes(["panel-hero-title"]).build());
    hero_text.append(&gtk::Label::builder().label(i18n::t(&lang, "hero_desc")).xalign(0.0).wrap(true).css_classes(["panel-hero-desc"]).build());
    let chips = gtk::Box::new(gtk::Orientation::Horizontal, 10);
    let chip1 = gtk::Label::builder().label(i18n::tf(&lang, "hero_chip_tools", &[("count", &state.borrow().actions.len().to_string())])).css_classes(["panel-chip"]).build();
    let chip2 = gtk::Label::builder().label(i18n::t(&lang, "hero_chip_real")).css_classes(["panel-chip"]).build();
    chips.append(&chip1); chips.append(&chip2);
    hero_text.append(&chips);
    hero_text.append(&gtk::Label::builder().label(i18n::t(&lang, "hero_meta")).xalign(0.0).wrap(true).css_classes(["panel-hero-meta"]).build());
    hero.append(&hero_text);

    let art_wrap = gtk::Box::new(gtk::Orientation::Vertical, 0);
    art_wrap.add_css_class("panel-hero-icon-wrap");
    art_wrap.set_valign(gtk::Align::Center); art_wrap.set_halign(gtk::Align::Center);
    let art = gtk::Image::from_icon_name("preferences-system-symbolic");
    art.set_pixel_size(84);
    art.add_css_class("panel-hero-art");
    art_wrap.append(&art);
    hero.append(&art_wrap);
    content.append(&hero);

    // stats
    let stats = gtk::FlowBox::new();
    stats.set_selection_mode(gtk::SelectionMode::None);
    stats.set_max_children_per_line(3); stats.set_min_children_per_line(1);
    stats.set_column_spacing(14); stats.set_row_spacing(14);
    let count = state.borrow().actions.len().to_string();
    for (icon, value, title, desc) in [
        ("system-run-symbolic", count, i18n::t(&lang, "stat_tools"), i18n::t(&lang, "stat_tools_desc")),
        ("utilities-terminal-symbolic", "PTY".to_string(), i18n::t(&lang, "stat_terminal"), i18n::t(&lang, "stat_terminal_desc")),
        ("preferences-color-symbolic", "GTK".to_string(), i18n::t(&lang, "stat_theme"), i18n::t(&lang, "stat_theme_desc")),
    ] {
        let card = gtk::Box::new(gtk::Orientation::Horizontal, 14);
        card.add_css_class("panel-stat");
        let icon_wrap = gtk::Box::new(gtk::Orientation::Vertical, 0);
        icon_wrap.add_css_class("panel-stat-icon");
        icon_wrap.set_valign(gtk::Align::Center);
        let ic = gtk::Image::from_icon_name(icon); ic.set_pixel_size(20);
        icon_wrap.append(&ic);
        card.append(&icon_wrap);
        let text = gtk::Box::new(gtk::Orientation::Vertical, 2);
        text.set_hexpand(true);
        let top = gtk::Box::new(gtk::Orientation::Horizontal, 8);
        top.append(&gtk::Label::builder().label(&value).xalign(0.0).css_classes(["panel-stat-value"]).build());
        top.append(&gtk::Label::builder().label(&title).xalign(0.0).valign(gtk::Align::End).css_classes(["panel-stat-title"]).build());
        text.append(&top);
        text.append(&gtk::Label::builder().label(&desc).xalign(0.0).wrap(true).css_classes(["panel-stat-label"]).build());
        card.append(&text);
        stats.insert(&card, -1);
    }
    content.append(&stats);

    // quick actions
    let qh = gtk::Box::new(gtk::Orientation::Vertical, 4);
    qh.append(&gtk::Label::builder().label(i18n::t(&lang, "quick_access")).xalign(0.0).css_classes(["panel-section-title"]).build());
    qh.append(&gtk::Label::builder().label(i18n::t(&lang, "quick_access_desc")).xalign(0.0).css_classes(["panel-section-desc"]).build());
    content.append(&qh);

    let actions_box = gtk::Box::new(gtk::Orientation::Vertical, 10);
    for action in state.borrow().actions.clone() {
        actions_box.append(&build_quick_action(&action, state, stack, runner, term_title, term_desc, status_label, stop_btn, entry, send_btn, buffer, term_scrolled, toast_overlay));
    }
    content.append(&actions_box);

    make_scrolled(&content).upcast()
}

fn build_quick_action(
    action: &Action,
    state: &Rc<RefCell<State>>,
    stack: &gtk::Stack,
    runner: &ScriptRunner,
    term_title: &gtk::Label,
    term_desc: &gtk::Label,
    status_label: &gtk::Label,
    stop_btn: &gtk::Button,
    entry: &gtk::Entry,
    send_btn: &gtk::Button,
    buffer: &gtk::TextBuffer,
    term_scrolled: &gtk::ScrolledWindow,
    toast_overlay: &adw::ToastOverlay,
) -> gtk::Widget {
    let lang = lang_of(state);
    let row = gtk::Box::new(gtk::Orientation::Horizontal, 18);
    row.add_css_class("panel-quick");
    let tile = gtk::Box::new(gtk::Orientation::Vertical, 0);
    tile.add_css_class("panel-card-icon"); tile.set_valign(gtk::Align::Center);
    let ic = gtk::Image::from_icon_name(action.icon_name); ic.set_pixel_size(24);
    tile.append(&ic); row.append(&tile);

    let text = gtk::Box::new(gtk::Orientation::Vertical, 4);
    text.set_hexpand(true); text.set_valign(gtk::Align::Center);
    text.append(&gtk::Label::builder().label(i18n::t(&lang, action.title_key)).xalign(0.0).wrap(true).css_classes(["panel-card-title"]).build());
    let meta = if action.needs_root { i18n::t(&lang, "needs_admin") } else { i18n::t(&lang, "local_action_terminal") };
    text.append(&gtk::Label::builder().label(meta).xalign(0.0).wrap(true).css_classes(["panel-card-meta"]).build());
    row.append(&text);

    let suffix = gtk::Box::new(gtk::Orientation::Horizontal, 12);
    suffix.set_valign(gtk::Align::Center);
    if action.needs_root {
        suffix.append(&gtk::Label::builder().label(i18n::t(&lang, "admin_badge")).css_classes(["panel-pill"]).valign(gtk::Align::Center).build());
    }
    let btn = gtk::Button::with_label(&i18n::t(&lang, "run_action"));
    btn.add_css_class("suggested-action");
    btn.add_css_class("panel-run-btn");
    let action_clone = action.clone();
    let state_c = state.clone(); let stack_c = stack.clone(); let runner_c = runner.clone();
    let term_title_c = term_title.clone(); let term_desc_c = term_desc.clone(); let status_label_c = status_label.clone();
    let stop_btn_c = stop_btn.clone(); let entry_c = entry.clone(); let send_btn_c = send_btn.clone();
    let buffer_c = buffer.clone(); let term_scrolled_c = term_scrolled.clone(); let toast_c = toast_overlay.clone();
    btn.connect_clicked(move |_| { run_action(&action_clone, &state_c, &stack_c, &runner_c, &term_title_c, &term_desc_c, &status_label_c, &stop_btn_c, &entry_c, &send_btn_c, &buffer_c, &term_scrolled_c, &toast_c); });
    suffix.append(&btn);
    row.append(&suffix);
    row.upcast()
}

fn build_actions_page(
    state: &Rc<RefCell<State>>,
    stack: &gtk::Stack,
    runner: &ScriptRunner,
    term_title: &gtk::Label,
    term_desc: &gtk::Label,
    status_label: &gtk::Label,
    stop_btn: &gtk::Button,
    entry: &gtk::Entry,
    send_btn: &gtk::Button,
    buffer: &gtk::TextBuffer,
    term_scrolled: &gtk::ScrolledWindow,
    toast_overlay: &adw::ToastOverlay,
) -> gtk::Widget {
    let lang = lang_of(state);
    let content = page_box();
    content.append(&gtk::Label::builder().label(i18n::t(&lang, "tools_available")).xalign(0.0).css_classes(["panel-section-title"]).build());
    content.append(&gtk::Label::builder().label(i18n::t(&lang, "tools_available_desc")).xalign(0.0).wrap(true).css_classes(["panel-section-desc"]).build());

    let flow = gtk::FlowBox::new();
    flow.set_selection_mode(gtk::SelectionMode::None);
    flow.set_max_children_per_line(1); flow.set_min_children_per_line(1);
    flow.set_column_spacing(18); flow.set_row_spacing(16);
    flow.set_homogeneous(false);

    for action in state.borrow().actions.clone() {
        let card = gtk::Box::new(gtk::Orientation::Vertical, 0);
        card.add_css_class("panel-action-card");
        card.set_hexpand(true);

        let inner = gtk::Box::new(gtk::Orientation::Vertical, 16);
        inner.set_margin_start(24); inner.set_margin_end(24); inner.set_margin_top(24); inner.set_margin_bottom(24);

        let top = gtk::Box::new(gtk::Orientation::Horizontal, 16);
        let tile = gtk::Box::new(gtk::Orientation::Vertical, 0);
        tile.add_css_class("panel-card-icon"); tile.set_valign(gtk::Align::Start);
        let ic = gtk::Image::from_icon_name(action.icon_name); ic.set_pixel_size(24);
        tile.append(&ic);
        top.append(&tile);

        let text = gtk::Box::new(gtk::Orientation::Vertical, 6);
        text.set_hexpand(true);
        let name_row = gtk::Box::new(gtk::Orientation::Horizontal, 10);
        name_row.append(&gtk::Label::builder().label(i18n::t(&lang, action.title_key)).xalign(0.0).wrap(true).hexpand(true).css_classes(["panel-card-title"]).build());
        if action.needs_root {
            name_row.append(&gtk::Label::builder().label(i18n::t(&lang, "admin_badge")).css_classes(["panel-pill"]).valign(gtk::Align::Start).build());
        }
        text.append(&name_row);
        let meta = if action.needs_root { i18n::t(&lang, "needs_admin") } else { i18n::t(&lang, "local_action") };
        text.append(&gtk::Label::builder().label(meta).xalign(0.0).wrap(true).css_classes(["panel-card-meta"]).build());
        top.append(&text);
        inner.append(&top);

        inner.append(&gtk::Label::builder().label(i18n::t(&lang, action.desc_key)).xalign(0.0).wrap(true).css_classes(["panel-card-desc"]).build());

        let footer = gtk::Box::new(gtk::Orientation::Horizontal, 10);
        footer.append(&gtk::Label::builder().label(i18n::t(&lang, "ready_to_run")).xalign(0.0).hexpand(true).css_classes(["panel-status-line"]).build());
        let cta = gtk::Box::new(gtk::Orientation::Horizontal, 6); cta.set_valign(gtk::Align::Center);
        cta.append(&gtk::Label::builder().label(i18n::t(&lang, "run")).css_classes(["panel-cta"]).build());
        cta.append(&gtk::Image::from_icon_name("go-next-symbolic"));
        footer.append(&cta);
        inner.append(&footer);

        card.append(&inner);

        // make whole card clickable
        let gesture = gtk::GestureClick::new();
        let action_clone = action.clone();
        let state_c = state.clone(); let stack_c = stack.clone(); let runner_c = runner.clone();
        let term_title_c = term_title.clone(); let term_desc_c = term_desc.clone(); let status_label_c = status_label.clone();
        let stop_btn_c = stop_btn.clone(); let entry_c = entry.clone(); let send_btn_c = send_btn.clone();
        let buffer_c = buffer.clone(); let term_scrolled_c = term_scrolled.clone(); let toast_c = toast_overlay.clone();
        gesture.connect_released(move |_, _, _, _| {
            run_action(&action_clone, &state_c, &stack_c, &runner_c, &term_title_c, &term_desc_c, &status_label_c, &stop_btn_c, &entry_c, &send_btn_c, &buffer_c, &term_scrolled_c, &toast_c);
        });
        card.add_controller(gesture);

        flow.insert(&card, -1);
    }

    content.append(&flow);
    make_scrolled(&content).upcast()
}

fn build_terminal_page(
    state: &Rc<RefCell<State>>,
    term_title: &gtk::Label,
    term_desc: &gtk::Label,
    term_scrolled: &gtk::ScrolledWindow,
    status_label: &gtk::Label,
    stop_btn: &gtk::Button,
    clear_btn: &gtk::Button,
    copy_btn: &gtk::Button,
    entry: &gtk::Entry,
    send_btn: &gtk::Button,
) -> gtk::Widget {
    let lang = lang_of(state);
    let content = page_box();
    content.append(&gtk::Label::builder().label(i18n::t(&lang, "terminal_title")).xalign(0.0).css_classes(["panel-section-title"]).build());
    content.append(&gtk::Label::builder().label(i18n::t(&lang, "terminal_desc")).xalign(0.0).wrap(true).css_classes(["panel-section-desc"]).build());

    let info = gtk::Box::new(gtk::Orientation::Vertical, 4);
    info.append(term_title);
    info.append(term_desc);
    content.append(&info);

    let terminal_card = gtk::Box::new(gtk::Orientation::Vertical, 0);
    terminal_card.add_css_class("panel-terminal");
    terminal_card.set_vexpand(true);
    terminal_card.set_hexpand(true);

    let header = gtk::Box::new(gtk::Orientation::Horizontal, 8);
    header.add_css_class("panel-terminal-header");
    header.set_margin_start(16); header.set_margin_end(12); header.set_margin_top(10); header.set_margin_bottom(10);

    let dots = gtk::Box::new(gtk::Orientation::Horizontal, 8);
    dots.set_valign(gtk::Align::Center);
    for cls in ["panel-term-dot-red", "panel-term-dot-yellow", "panel-term-dot-green"] {
        let d = gtk::Box::new(gtk::Orientation::Vertical, 0);
        d.add_css_class("panel-term-dot");
        d.add_css_class(cls);
        d.set_valign(gtk::Align::Center);
        dots.append(&d);
    }
    header.append(&dots);

    let out_label = gtk::Label::builder().label(i18n::t(&lang, "terminal_output")).xalign(0.0).hexpand(true).margin_start(10).build();
    out_label.add_css_class("panel-terminal-title");
    header.append(&out_label);
    header.append(status_label);
    header.append(stop_btn);
    header.append(copy_btn);
    header.append(clear_btn);
    terminal_card.append(&header);
    terminal_card.append(term_scrolled);

    let input_row = gtk::Box::new(gtk::Orientation::Horizontal, 0);
    input_row.add_css_class("panel-terminal-input");
    let input_inner = gtk::Box::new(gtk::Orientation::Horizontal, 10);
    input_inner.set_margin_start(14); input_inner.set_margin_end(14); input_inner.set_margin_top(10); input_inner.set_margin_bottom(10);
    input_inner.set_hexpand(true);
    input_inner.append(&gtk::Label::builder().label("$").css_classes(["panel-prompt"]).build());
    input_inner.append(entry);
    input_inner.append(send_btn);
    input_row.append(&input_inner);
    terminal_card.append(&input_row);

    content.append(&terminal_card);
    content.set_vexpand(true);
    content.upcast()
}

fn run_action(
    action: &Action,
    state: &Rc<RefCell<State>>,
    stack: &gtk::Stack,
    runner: &ScriptRunner,
    term_title: &gtk::Label,
    term_desc: &gtk::Label,
    status_label: &gtk::Label,
    stop_btn: &gtk::Button,
    entry: &gtk::Entry,
    send_btn: &gtk::Button,
    buffer: &gtk::TextBuffer,
    term_scrolled: &gtk::ScrolledWindow,
    toast_overlay: &adw::ToastOverlay,
) {
    let lang = lang_of(state);
    if runner.is_running() {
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

    term_title.set_label(&i18n::t(&lang, action.title_key));
    term_desc.set_label(&i18n::t(&lang, action.desc_key));
    status_label.set_label(&i18n::tf(&lang, "running_action", &[("name", &i18n::t(&lang, action.title_key))]));
    clear_css_classes(status_label);
    status_label.add_css_class("panel-status-line-running");
    stop_btn.set_sensitive(true);
    entry.set_sensitive(true);
    send_btn.set_sensitive(true);
    stack.set_visible_child_name("terminal");
    buffer.set_text("");
    append_output(buffer, &format!("$ bash {}\n", script.display()));

    let (tx_out, rx_out) = async_channel::unbounded::<String>();
    let (tx_done, rx_done) = async_channel::unbounded::<i32>();

    let on_output = move |text: String| { let _ = tx_out.send_blocking(text); };
    let on_finished = move |code: i32| { let _ = tx_done.send_blocking(code); };

    let buffer_out = buffer.clone();
    let scroll_out = term_scrolled.clone();
    glib::MainContext::default().spawn_local(async move {
        while let Ok(text) = rx_out.recv().await {
            append_output(&buffer_out, &text);
            scroll_to_end(&scroll_out);
        }
    });

    let state_done = state.clone();
    let status_done = status_label.clone();
    let stop_done = stop_btn.clone();
    let entry_done = entry.clone();
    let send_done = send_btn.clone();
    let toast_done = toast_overlay.clone();
    glib::MainContext::default().spawn_local(async move {
        if let Ok(code) = rx_done.recv().await {
            let lang = state_done.borrow().lang.clone();
            stop_done.set_sensitive(false);
            entry_done.set_sensitive(false);
            send_done.set_sensitive(false);
            clear_css_classes(&status_done);
            if code == 0 {
                status_done.set_label(&i18n::t(&lang, "status_done"));
                status_done.add_css_class("panel-status-line-ok");
                toast_done.add_toast(adw::Toast::new(&i18n::t(&lang, "action_done")));
            } else {
                status_done.set_label(&i18n::tf(&lang, "status_error_code", &[("code", &code.to_string())]));
                status_done.add_css_class("panel-status-line-error");
                toast_done.add_toast(adw::Toast::new(&i18n::t(&lang, "action_failed")));
            }
        }
    });

    runner.run(&script, on_output, on_finished);
}

fn build_settings_page(
    state: &Rc<RefCell<State>>,
    version_label: &gtk::Label,
    update_status: &gtk::Label,
    check_btn: &gtk::Button,
    update_btn: &gtk::Button,
    open_backups_btn: &gtk::Button,
    backup_label: &gtk::Label,
    toast_overlay: &adw::ToastOverlay,
) -> gtk::Widget {
    let lang = lang_of(state);
    let content = page_box();
    content.append(&gtk::Label::builder().label(i18n::t(&lang, "settings_title")).xalign(0.0).css_classes(["panel-section-title"]).build());
    content.append(&gtk::Label::builder().label(i18n::t(&lang, "settings_desc")).xalign(0.0).wrap(true).css_classes(["panel-section-desc"]).build());

    let lang_card = gtk::Box::new(gtk::Orientation::Vertical, 0);
    lang_card.add_css_class("panel-settings-card");
    let lang_inner = gtk::Box::new(gtk::Orientation::Vertical, 12);
    lang_inner.set_margin_start(18); lang_inner.set_margin_end(18); lang_inner.set_margin_top(18); lang_inner.set_margin_bottom(18);
    lang_inner.append(&gtk::Label::builder().label(i18n::t(&lang, "language_section")).xalign(0.0).css_classes(["panel-card-title"]).build());
    lang_inner.append(&gtk::Label::builder().label(i18n::t(&lang, "language_section_desc")).xalign(0.0).wrap(true).css_classes(["panel-section-desc"]).build());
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
    lang_inner.append(&dropdown);
    lang_card.append(&lang_inner);
    content.append(&lang_card);

    let upd_card = gtk::Box::new(gtk::Orientation::Vertical, 0);
    upd_card.add_css_class("panel-settings-card");
    let upd_inner = gtk::Box::new(gtk::Orientation::Vertical, 12);
    upd_inner.set_margin_start(18); upd_inner.set_margin_end(18); upd_inner.set_margin_top(18); upd_inner.set_margin_bottom(18);
    upd_inner.append(&gtk::Label::builder().label(i18n::t(&lang, "updates_section")).xalign(0.0).css_classes(["panel-card-title"]).build());
    upd_inner.append(&gtk::Label::builder().label(i18n::t(&lang, "updates_section_desc")).xalign(0.0).wrap(true).css_classes(["panel-section-desc"]).build());
    upd_inner.append(version_label);
    upd_inner.append(update_status);
    upd_inner.append(backup_label);
    let row = gtk::Box::new(gtk::Orientation::Horizontal, 8);
    row.append(check_btn); row.append(update_btn); row.append(open_backups_btn);
    upd_inner.append(&row);
    upd_card.append(&upd_inner);
    content.append(&upd_card);

    // update handlers
    {
        let state_c = state.clone(); let status_c = update_status.clone(); let update_btn_c = update_btn.clone();
        check_btn.connect_clicked(move |_| {
            let lang = state_c.borrow().lang.clone();
            status_c.set_label(&i18n::t(&lang, "checking_updates"));
            update_btn_c.set_sensitive(false);
            let (tx, rx) = async_channel::unbounded::<updater::UpdateCheckResult>();
            std::thread::spawn(move || { let _ = tx.send_blocking(updater::check_for_updates()); });
            let status_cc = status_c.clone(); let update_btn_cc = update_btn_c.clone(); let state_cc = state_c.clone();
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
                }
            });
        });
    }
    {
        let state_c = state.clone(); let status_c = update_status.clone(); let backup_c = backup_label.clone();
        let toast_c = toast_overlay.clone(); let update_btn_c = update_btn.clone();
        update_btn.connect_clicked(move |_| {
            let lang = state_c.borrow().lang.clone();
            status_c.set_label(&i18n::t(&lang, "updating"));
            update_btn_c.set_sensitive(false);
            let (tx, rx) = async_channel::unbounded::<updater::UpdateResult>();
            std::thread::spawn(move || { let _ = tx.send_blocking(updater::perform_update()); });
            let status_cc = status_c.clone(); let backup_cc = backup_c.clone(); let toast_cc = toast_c.clone(); let state_cc = state_c.clone();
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
        let state_c = state.clone(); let toast_c = toast_overlay.clone();
        open_backups_btn.connect_clicked(move |_| {
            let lang = state_c.borrow().lang.clone();
            if !updater::open_backups_folder() { toast_c.add_toast(adw::Toast::new(&i18n::t(&lang, "backups_dir_missing"))); }
        });
    }

    make_scrolled(&content).upcast()
}

fn build_about_page(state: &Rc<RefCell<State>>) -> gtk::Widget {
    let lang = lang_of(state);
    let content = page_box();
    content.append(&gtk::Label::builder().label(i18n::t(&lang, "about_page_title")).xalign(0.0).css_classes(["panel-section-title"]).build());
    content.append(&gtk::Label::builder().label(i18n::t(&lang, "about_page_desc")).xalign(0.0).wrap(true).css_classes(["panel-section-desc"]).build());

    let card = gtk::Box::new(gtk::Orientation::Vertical, 0);
    card.add_css_class("panel-settings-card");
    let inner = gtk::Box::new(gtk::Orientation::Vertical, 16);
    inner.set_margin_start(20); inner.set_margin_end(20); inner.set_margin_top(20); inner.set_margin_bottom(20);
    let head = gtk::Box::new(gtk::Orientation::Horizontal, 16);
    let logo = gtk::Box::new(gtk::Orientation::Vertical, 0);
    logo.add_css_class("panel-logo"); logo.set_valign(gtk::Align::Start);
    logo.append(&gtk::Image::from_icon_name("applications-system-symbolic"));
    head.append(&logo);
    let text = gtk::Box::new(gtk::Orientation::Vertical, 6);
    text.append(&gtk::Label::builder().label(i18n::t(&lang, "app_title")).xalign(0.0).css_classes(["panel-card-title"]).build());
    text.append(&gtk::Label::builder().label(i18n::tf(&lang, "version_label", &[("version", &updater::current_version())])).xalign(0.0).css_classes(["panel-card-meta"]).build());
    head.append(&text);
    inner.append(&head);
    inner.append(&gtk::Label::builder().label(i18n::t(&lang, "about_long_desc")).xalign(0.0).wrap(true).css_classes(["panel-section-desc"]).build());
    let link = gtk::LinkButton::with_label("https://github.com/FernandoGabrielSilva/Painel", &i18n::t(&lang, "project_page"));
    link.set_halign(gtk::Align::Start);
    inner.append(&link);
    card.append(&inner);
    content.append(&card);
    make_scrolled(&content).upcast()
}
