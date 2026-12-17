use std::collections::HashMap;

#[derive(Clone, Debug)]
pub struct Language { pub code: &'static str, pub name: &'static str }

pub fn languages() -> Vec<Language> {
    vec![
        Language { code: "af_ZA", name: "Afrikaans" },
        Language { code: "am_ET", name: "አማርኛ" },
        Language { code: "ar_SA", name: "العربية" },
        Language { code: "az_AZ", name: "Azərbaycan" },
        Language { code: "be_BY", name: "Беларуская" },
        Language { code: "bg_BG", name: "Български" },
        Language { code: "bn_BD", name: "বাংলা" },
        Language { code: "bs_BA", name: "Bosanski" },
        Language { code: "ca_ES", name: "Català" },
        Language { code: "cs_CZ", name: "Čeština" },
        Language { code: "cy_GB", name: "Cymraeg" },
        Language { code: "da_DK", name: "Dansk" },
        Language { code: "de_DE", name: "Deutsch" },
        Language { code: "el_GR", name: "Ελληνικά" },
        Language { code: "en_US", name: "English (US)" },
        Language { code: "en_GB", name: "English (UK)" },
        Language { code: "es_ES", name: "Español (España)" },
        Language { code: "es_MX", name: "Español (México)" },
        Language { code: "et_EE", name: "Eesti" },
        Language { code: "eu_ES", name: "Euskara" },
        Language { code: "fa_IR", name: "فارسی" },
        Language { code: "fi_FI", name: "Suomi" },
        Language { code: "fil_PH", name: "Filipino" },
        Language { code: "fr_FR", name: "Français" },
        Language { code: "ga_IE", name: "Gaeilge" },
        Language { code: "gl_ES", name: "Galego" },
        Language { code: "gu_IN", name: "ગુજરાતી" },
        Language { code: "he_IL", name: "עברית" },
        Language { code: "hi_IN", name: "हिन्दी" },
        Language { code: "hr_HR", name: "Hrvatski" },
        Language { code: "hu_HU", name: "Magyar" },
        Language { code: "hy_AM", name: "Հայերեն" },
        Language { code: "id_ID", name: "Bahasa Indonesia" },
        Language { code: "is_IS", name: "Íslenska" },
        Language { code: "it_IT", name: "Italiano" },
        Language { code: "ja_JP", name: "日本語" },
        Language { code: "ka_GE", name: "ქართული" },
        Language { code: "kk_KZ", name: "Қазақша" },
        Language { code: "km_KH", name: "ខ្មែរ" },
        Language { code: "kn_IN", name: "ಕನ್ನಡ" },
        Language { code: "ko_KR", name: "한국어" },
        Language { code: "lo_LA", name: "ລາວ" },
        Language { code: "lt_LT", name: "Lietuvių" },
        Language { code: "lv_LV", name: "Latviešu" },
        Language { code: "mk_MK", name: "Македонски" },
        Language { code: "ml_IN", name: "മലയാളം" },
        Language { code: "mn_MN", name: "Монгол" },
        Language { code: "mr_IN", name: "मराठी" },
        Language { code: "ms_MY", name: "Bahasa Melayu" },
        Language { code: "my_MM", name: "မြန်မာ" },
        Language { code: "nb_NO", name: "Norsk Bokmål" },
        Language { code: "ne_NP", name: "नेपाली" },
        Language { code: "nl_NL", name: "Nederlands" },
        Language { code: "pa_IN", name: "ਪੰਜਾਬੀ" },
        Language { code: "pl_PL", name: "Polski" },
        Language { code: "pt_BR", name: "Português (Brasil)" },
        Language { code: "pt_PT", name: "Português (Portugal)" },
        Language { code: "ro_RO", name: "Română" },
        Language { code: "ru_RU", name: "Русский" },
        Language { code: "si_LK", name: "සිංහල" },
        Language { code: "sk_SK", name: "Slovenčina" },
        Language { code: "sl_SI", name: "Slovenščina" },
        Language { code: "sq_AL", name: "Shqip" },
        Language { code: "sr_RS", name: "Српски" },
        Language { code: "sv_SE", name: "Svenska" },
        Language { code: "sw_KE", name: "Kiswahili" },
        Language { code: "ta_IN", name: "தமிழ்" },
        Language { code: "te_IN", name: "తెలుగు" },
        Language { code: "th_TH", name: "ไทย" },
        Language { code: "tr_TR", name: "Türkçe" },
        Language { code: "uk_UA", name: "Українська" },
        Language { code: "ur_PK", name: "اردو" },
        Language { code: "uz_UZ", name: "Oʻzbekcha" },
        Language { code: "vi_VN", name: "Tiếng Việt" },
        Language { code: "zh_CN", name: "简体中文" },
        Language { code: "zh_TW", name: "繁體中文" },
        Language { code: "zu_ZA", name: "isiZulu" },
    ]
}

pub fn language_index(code: &str) -> u32 {
    let langs = languages();
    langs.iter().position(|l| l.code == code).unwrap_or_else(|| langs.iter().position(|l| l.code == "pt_BR").unwrap_or(0)) as u32
}

fn en_map() -> HashMap<&'static str, &'static str> {
    let mut m = HashMap::new();
    m.insert("app_title", "Panel");
    m.insert("nav", "NAVIGATION");
    m.insert("overview", "Overview");
    m.insert("actions", "Actions");
    m.insert("terminal", "Terminal");
    m.insert("settings", "Settings");
    m.insert("system_ready", "System ready");
    m.insert("theme_detecting", "Theme: detecting…");
    m.insert("theme_label", "Theme: {source} · {mode}");
    m.insert("theme_dark", "Dark");
    m.insert("theme_light", "Light");
    m.insert("theme_follows", "Accent and surfaces follow {source} ({mode}).");
    m.insert("theme_active", "Active system theme");
    m.insert("status_ready", "Ready to run system actions.");
    m.insert("mode_idle", "idle");
    m.insert("mode_running", "running");
    m.insert("mode_success", "success");
    m.insert("mode_error", "error {code}");
    m.insert("eyebrow", "SYSTEM PANEL");
    m.insert("hero_title", "System tools, in one place.");
    m.insert("hero_desc", "Run maintenance actions and follow live output in the integrated terminal.");
    m.insert("hero_chip_tools", "{count} tools available");
    m.insert("stat_tools", "Tools");
    m.insert("stat_tools_desc", "Actions available in the panel");
    m.insert("stat_terminal", "Real terminal");
    m.insert("stat_terminal_desc", "Live output and interactive input");
    m.insert("stat_theme", "System theme");
    m.insert("stat_theme_desc", "Colors follow Noctalia/GTK");
    m.insert("quick_access", "Quick access");
    m.insert("quick_access_desc", "Two tools ready to run in the integrated terminal.");
    m.insert("tools_available", "Available tools");
    m.insert("tools_available_desc", "Run real system scripts. Output and interaction appear in the terminal.");
    m.insert("run", "Run");
    m.insert("running", "Running…");
    m.insert("ready_to_run", "Ready to run");
    m.insert("running_in_terminal", "Running in terminal…");
    m.insert("done_success", "Completed successfully");
    m.insert("failed_code", "Failed (code {code})");
    m.insert("admin_badge", "ADMIN");
    m.insert("needs_admin", "Requires administrator password");
    m.insert("local_action", "Local system action");
    m.insert("local_action_terminal", "Runs locally in the integrated terminal");
    m.insert("terminal_title", "Integrated terminal");
    m.insert("terminal_desc", "Live output and interactive input for passwords and system prompts.");
    m.insert("terminal_output", "System output");
    m.insert("terminal_placeholder_idle", "Run an action to type here (e.g. sudo password)");
    m.insert("terminal_placeholder_running", "Type here and press Enter (sudo password, answers...)");
    m.insert("terminal_ready", "Ready. Choose an action to see output here.\n");
    m.insert("minimize_output", "Minimize output");
    m.insert("restore_output", "Restore output");
    m.insert("stop_execution", "Stop execution");
    m.insert("copy_output", "Copy output");
    m.insert("clear_output", "Clear output");
    m.insert("output_copied", "Output copied.");
    m.insert("clipboard_unavailable", "Clipboard unavailable.");
    m.insert("already_running", "An action is already running.");
    m.insert("script_not_found", "Script not found: {path}");
    m.insert("script_not_found_status", "Script not found");
    m.insert("no_running_script", "No script is running.");
    m.insert("finished_ok", "Completed successfully.");
    m.insert("finished_fail", "Failed (code {code}).");
    m.insert("toast_ok", "Action completed successfully.");
    m.insert("toast_fail", "Action finished with code {code}.");
    m.insert("send", "Send");
    m.insert("about", "About");
    m.insert("about_page_title", "About Panel");
    m.insert("about_page_desc", "Application and environment information.");
    m.insert("about_app_name", "Panel");
    m.insert("about_version", "Version");
    m.insert("about_description", "System tools in a modern GTK panel, with dynamic theming and an integrated terminal.");
    m.insert("about_tech", "Technology");
    m.insert("about_tech_value", "Python + GTK 4 + libadwaita");
    m.insert("about_theme", "Theme");
    m.insert("about_theme_value", "Dynamic system colors (Noctalia/GTK)");
    m.insert("about_license", "License");
    m.insert("about_license_value", "Personal use / see repository");
    m.insert("about_body", "Panel\nSystem tools\nGTK 4 + libadwaita");
    m.insert("settings_title", "Settings");
    m.insert("settings_desc", "Language and updates for Panel.");
    m.insert("language_section", "Language");
    m.insert("language_section_desc", "Choose the interface language. Changes apply immediately.");
    m.insert("language_label", "Interface language");
    m.insert("updates_section", "Updates");
    m.insert("updates_section_desc", "Check for new versions and update safely. A backup is created before applying.");
    m.insert("update_status_label", "Status");
    m.insert("update_not_checked", "Not checked yet.");
    m.insert("check_updates", "Check for updates");
    m.insert("checking_updates", "Checking for updates…");
    m.insert("update_available", "Update available. A newer version was found.");
    m.insert("update_up_to_date", "You're already on the latest version ({version}).");
    m.insert("update_no_git", "This installation does not support automatic updates. Download the latest version from the releases page.");
    m.insert("update_available_release", "New version available ({remote}).");
    m.insert("update_no_remote", "No Git remote configured.");
    m.insert("update_dirty", "Local changes detected; commit/stash before updating.");
    m.insert("update_check_failed", "Failed to check updates: {error}");
    m.insert("update_now", "Update now");
    m.insert("updating", "Updating…");
    m.insert("update_done", "Update completed. Restart Panel to apply.");
    m.insert("update_failed", "Update failed: {error}");
    m.insert("backup_created", "Backup created at: {path}");
    m.insert("backup_failed", "Failed to create backup: {error}");
    m.insert("restore_backup", "Backup saved at: {path}. You can restore it manually if needed.");
    m.insert("never", "never");
    m.insert("last_checked", "Last check: {value}");
    m.insert("version_label", "Installed version: {version}");
    m.insert("restart_needed", "Restart the app to load the new version.");
    m.insert("open_backups", "Open backups folder");
    m.insert("backups_dir_missing", "Backups folder does not exist yet.");
    m.insert("action_wallpaper-engine_title", "Install Wallpaper Engine (KDE + Noctalia)");
    m.insert("action_wallpaper-engine_desc", "Downloads the linux-wallpaperengine-kde portable build, installs it to ~/.local/share, checks Steam assets, and configures the Noctalia W Engine plugin.");
    m.insert("action_sudo-pwfeedback_title", "Show asterisks when typing sudo password");
    m.insert("action_sudo-pwfeedback_desc", "Adds 'Defaults pwfeedback' in /etc/sudoers.d/pwfeedback to show * while typing the sudo password.");
    m.insert("app_subtitle", "System tools in one place");
    m.insert("nav_overview", "Overview");
    m.insert("nav_actions", "Actions");
    m.insert("nav_terminal", "Terminal");
    m.insert("nav_settings", "Settings");
    m.insert("nav_about", "About");
    m.insert("main_menu", "NAVIGATION");
    m.insert("ready", "Ready");
    m.insert("run_action", "Run");
    m.insert("hero_chip_real", "Real system actions");
    m.insert("hero_meta", "GTK4/libadwaita interface with integrated terminal and real scripts.");
    m.insert("copied", "Copied to clipboard.");
    m.insert("project_page", "Project page");
    m.insert("about_long_desc", "A graphical panel to run common system actions with transparency, integrated terminal, and updates.");
    m.insert("status_idle", "Waiting for an action.");
    m.insert("status_done", "Completed successfully.");
    m.insert("status_error_code", "Failed (code {code}).");
    m.insert("terminal_idle", "No action running");
    m.insert("terminal_idle_desc", "Select an action to see output here.");
    m.insert("terminal_page_desc", "Follow output in real time and interact with the script when needed.");
    m.insert("running_action", "Running: {name}");
    m.insert("action_running", "An action is already running.");
    m.insert("action_done", "Action completed.");
    m.insert("action_failed", "Action failed.");
    m.insert("language_changed_restart", "Language saved. Restart the app to fully apply.");
    m
}

fn pt_map() -> HashMap<&'static str, &'static str> {
    let mut m = HashMap::new();
    m.insert("app_title", "Painel");
    m.insert("nav", "NAVEGAÇÃO");
    m.insert("overview", "Visão geral");
    m.insert("actions", "Ações");
    m.insert("terminal", "Terminal");
    m.insert("settings", "Configurações");
    m.insert("system_ready", "Sistema pronto");
    m.insert("theme_detecting", "Tema: detectando…");
    m.insert("theme_label", "Tema: {source} · {mode}");
    m.insert("theme_dark", "Escuro");
    m.insert("theme_light", "Claro");
    m.insert("theme_follows", "Acento e superfícies acompanham {source} ({mode}).");
    m.insert("theme_active", "Tema do sistema ativo");
    m.insert("status_ready", "Pronto para executar ações do sistema.");
    m.insert("mode_idle", "ocioso");
    m.insert("mode_running", "executando");
    m.insert("mode_success", "sucesso");
    m.insert("mode_error", "erro {code}");
    m.insert("eyebrow", "PAINEL DO SISTEMA");
    m.insert("hero_title", "Ferramentas do sistema, em um só lugar.");
    m.insert("hero_desc", "Execute ações de manutenção e acompanhe a saída em tempo real no terminal integrado.");
    m.insert("hero_chip_tools", "{count} ferramentas disponíveis");
    m.insert("stat_tools", "Ferramentas");
    m.insert("stat_tools_desc", "Ações disponíveis no painel");
    m.insert("stat_terminal", "Terminal real");
    m.insert("stat_terminal_desc", "Saída ao vivo e entrada interativa");
    m.insert("stat_theme", "Tema do sistema");
    m.insert("stat_theme_desc", "Cores acompanham Noctalia/GTK");
    m.insert("quick_access", "Acesso rápido");
    m.insert("quick_access_desc", "Duas ferramentas prontas para execução no terminal integrado.");
    m.insert("tools_available", "Ferramentas disponíveis");
    m.insert("tools_available_desc", "Execute scripts reais do sistema. A saída e a interação aparecem no terminal.");
    m.insert("run", "Executar");
    m.insert("running", "Executando…");
    m.insert("ready_to_run", "Pronta para executar");
    m.insert("running_in_terminal", "Executando no terminal…");
    m.insert("done_success", "Concluída com sucesso");
    m.insert("failed_code", "Falhou (código {code})");
    m.insert("admin_badge", "ADMIN");
    m.insert("needs_admin", "Requer senha do administrador");
    m.insert("local_action", "Ação local do sistema");
    m.insert("local_action_terminal", "Execução local no terminal integrado");
    m.insert("terminal_title", "Terminal integrado");
    m.insert("terminal_desc", "Saída ao vivo e entrada interativa para senhas e respostas do sistema.");
    m.insert("terminal_output", "Saída do sistema");
    m.insert("terminal_placeholder_idle", "Execute uma ação para digitar aqui (ex.: senha do sudo)");
    m.insert("terminal_placeholder_running", "Digite aqui e pressione Enter (senha do sudo, respostas...)");
    m.insert("terminal_ready", "Pronto. Escolha uma ação para ver a saída aqui.\n");
    m.insert("minimize_output", "Minimizar saída");
    m.insert("restore_output", "Restaurar saída");
    m.insert("stop_execution", "Parar execução");
    m.insert("copy_output", "Copiar saída");
    m.insert("clear_output", "Limpar saída");
    m.insert("output_copied", "Saída copiada.");
    m.insert("clipboard_unavailable", "Área de transferência indisponível.");
    m.insert("already_running", "Já existe uma ação em execução.");
    m.insert("script_not_found", "Script não encontrado: {path}");
    m.insert("script_not_found_status", "Script não encontrado");
    m.insert("no_running_script", "Nenhum script em execução.");
    m.insert("finished_ok", "Concluído com sucesso.");
    m.insert("finished_fail", "Falhou (código {code}).");
    m.insert("toast_ok", "Ação concluída com sucesso.");
    m.insert("toast_fail", "Ação finalizada com código {code}.");
    m.insert("send", "Enviar");
    m.insert("about", "Sobre");
    m.insert("about_page_title", "Sobre o Painel");
    m.insert("about_page_desc", "Informações do aplicativo e do ambiente.");
    m.insert("about_app_name", "Painel");
    m.insert("about_version", "Versão");
    m.insert("about_description", "Ferramentas do sistema em um painel GTK moderno, com tema dinâmico e terminal integrado.");
    m.insert("about_tech", "Tecnologia");
    m.insert("about_tech_value", "Python + GTK 4 + libadwaita");
    m.insert("about_theme", "Tema");
    m.insert("about_theme_value", "Cores dinâmicas do sistema (Noctalia/GTK)");
    m.insert("about_license", "Licença");
    m.insert("about_license_value", "Uso pessoal / conforme repositório");
    m.insert("about_body", "Painel\nFerramentas do sistema\nGTK 4 + libadwaita");
    m.insert("settings_title", "Configurações");
    m.insert("settings_desc", "Idioma e atualizações do Painel.");
    m.insert("language_section", "Idioma");
    m.insert("language_section_desc", "Escolha o idioma da interface. A mudança é aplicada imediatamente.");
    m.insert("language_label", "Idioma da interface");
    m.insert("updates_section", "Atualizações");
    m.insert("updates_section_desc", "Verifique novas versões e atualize com segurança. Um backup é criado antes de aplicar.");
    m.insert("update_status_label", "Status");
    m.insert("update_not_checked", "Ainda não verificado.");
    m.insert("check_updates", "Verificar atualização");
    m.insert("checking_updates", "Verificando atualizações…");
    m.insert("update_available", "Atualização disponível. Uma nova versão foi encontrada.");
    m.insert("update_up_to_date", "Você já está na versão mais recente ({version}).");
    m.insert("update_no_git", "Esta instalação não suporta atualização automática. Baixe a versão mais recente na página de releases.");
    m.insert("update_available_release", "Nova versão disponível ({remote}).");
    m.insert("update_no_remote", "Nenhum remoto Git configurado.");
    m.insert("update_dirty", "Há alterações locais; faça commit/stash antes de atualizar.");
    m.insert("update_check_failed", "Falha ao verificar atualizações: {error}");
    m.insert("update_now", "Atualizar agora");
    m.insert("updating", "Atualizando…");
    m.insert("update_done", "Atualização concluída. Reinicie o Painel para aplicar.");
    m.insert("update_failed", "Falha na atualização: {error}");
    m.insert("backup_created", "Backup criado em: {path}");
    m.insert("backup_failed", "Falha ao criar backup: {error}");
    m.insert("restore_backup", "Backup salvo em: {path}. Você pode restaurá-lo manualmente se necessário.");
    m.insert("never", "nunca");
    m.insert("last_checked", "Última verificação: {value}");
    m.insert("version_label", "Versão instalada: {version}");
    m.insert("restart_needed", "Reinicie o aplicativo para carregar a nova versão.");
    m.insert("open_backups", "Abrir pasta de backups");
    m.insert("backups_dir_missing", "A pasta de backups ainda não existe.");
    m.insert("action_wallpaper-engine_title", "Instalar Wallpaper Engine (KDE + Noctalia)");
    m.insert("action_wallpaper-engine_desc", "Baixa o portable do linux-wallpaperengine-kde, instala em ~/.local/share, confere os assets da Steam e configura o plugin W Engine do Noctalia.");
    m.insert("action_sudo-pwfeedback_title", "Ativar asteriscos na senha do sudo");
    m.insert("action_sudo-pwfeedback_desc", "Adiciona 'Defaults pwfeedback' em /etc/sudoers.d/pwfeedback para mostrar * ao digitar a senha do sudo.");
    m.insert("app_subtitle", "Ferramentas do sistema em um só lugar");
    m.insert("nav_overview", "Visão geral");
    m.insert("nav_actions", "Ações");
    m.insert("nav_terminal", "Terminal");
    m.insert("nav_settings", "Configurações");
    m.insert("nav_about", "Sobre");
    m.insert("main_menu", "NAVEGAÇÃO");
    m.insert("ready", "Pronto");
    m.insert("run_action", "Executar");
    m.insert("hero_chip_real", "Ações reais do sistema");
    m.insert("hero_meta", "Interface GTK4/libadwaita com terminal integrado e scripts reais.");
    m.insert("copied", "Copiado para a área de transferência.");
    m.insert("project_page", "Página do projeto");
    m.insert("about_long_desc", "Painel gráfico para executar ações comuns do sistema com transparência, terminal integrado e atualizações.");
    m.insert("status_idle", "Aguardando uma ação.");
    m.insert("status_done", "Concluído com sucesso.");
    m.insert("status_error_code", "Falhou (código {code}).");
    m.insert("terminal_idle", "Nenhuma ação em execução");
    m.insert("terminal_idle_desc", "Selecione uma ação para ver a saída aqui.");
    m.insert("terminal_page_desc", "Acompanhe a saída em tempo real e interaja com o script quando necessário.");
    m.insert("running_action", "Executando: {name}");
    m.insert("action_running", "Já existe uma ação em execução.");
    m.insert("action_done", "Ação concluída.");
    m.insert("action_failed", "A ação falhou.");
    m.insert("language_changed_restart", "Idioma salvo. Reinicie o app para aplicar completamente.");
    m
}

pub fn t(lang: &str, key: &str) -> String {
    let en = en_map();
    let pt = pt_map();
    let val = match lang {
        "pt_BR" => pt.get(key).copied().or_else(|| en.get(key).copied()),
        _ => en.get(key).copied().or_else(|| pt.get(key).copied()),
    };
    val.unwrap_or(key).to_string()
}

pub fn tf(lang: &str, key: &str, args: &[(&str, &str)]) -> String {
    let mut s = t(lang, key);
    for (k,v) in args {
        s = s.replace(&format!("{{{}}}", k), v);
    }
    s
}
