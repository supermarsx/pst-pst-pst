use std::process::Command;

fn cli() -> Command {
    Command::new(env!("CARGO_BIN_EXE_pst-pst-pst"))
}

#[test]
fn cli_reports_workspace_version() {
    let output = cli().arg("--version").output().expect("launch CLI");
    assert!(output.status.success());
    assert_eq!(
        String::from_utf8_lossy(&output.stdout).trim(),
        format!("pst-pst-pst {}", env!("CARGO_PKG_VERSION"))
    );
}

#[test]
fn missing_input_is_a_failure_not_an_empty_report() {
    let missing = std::env::temp_dir().join(format!(
        "pst-pst-pst-{}-missing-test-input.pst",
        std::process::id()
    ));
    assert!(!missing.exists());
    let output = cli()
        .args(["--output", "json", "info"])
        .arg(missing)
        .output()
        .expect("launch CLI");
    assert!(!output.status.success());
    assert!(output.stdout.is_empty());
    assert!(String::from_utf8_lossy(&output.stderr).contains("command failed"));
}

#[test]
fn command_models_keep_required_paths_and_preserve_explicit_modes() {
    use pst_pst_pst_common::{InfoCommand, RuntimeConfig, SearchMode};
    assert!(serde_json::from_str::<InfoCommand>("{}").is_err());
    let info: InfoCommand = serde_json::from_str(r#"{"file":"sample.pst"}"#).unwrap();
    assert_eq!(info.file.to_str(), Some("sample.pst"));
    let runtime: RuntimeConfig = serde_json::from_str(r#"{"search_mode":"hybrid"}"#).unwrap();
    assert_eq!(runtime.search_mode, SearchMode::Hybrid);
}

#[test]
fn preview_metadata_is_marked_degraded_and_source_is_read_only() {
    let dir =
        std::env::temp_dir().join(format!("pst-pst-pst-{}-preview-smoke", std::process::id()));
    std::fs::create_dir(&dir).expect("create isolated fixture directory");
    let file = dir.join("synthetic.pst");
    let bytes = b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1 synthetic preview fixture";
    std::fs::write(&file, bytes).expect("write fixture");
    let output = cli().args(["--output", "json", "info"]).arg(&file).output();
    let after = std::fs::read(&file);
    std::fs::remove_dir_all(&dir).expect("remove fixture");
    let output = output.expect("launch CLI");
    assert!(
        output.status.success(),
        "{}",
        String::from_utf8_lossy(&output.stderr)
    );
    assert_eq!(after.expect("read untouched fixture"), bytes);
    let response: serde_json::Value = serde_json::from_slice(&output.stdout).unwrap();
    assert_eq!(response["Mailbox"]["container_format"], "Pst");
    assert_eq!(response["Mailbox"]["state"], "Degraded");
    assert_eq!(response["Mailbox"]["is_read_only"], true);
}
