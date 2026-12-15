use std::{fs, path::PathBuf, process::Command};

fn fixture() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("tests/fixtures/empty.pst")
}

fn run(args: &[&str]) -> std::process::Output {
    Command::new(env!("CARGO_BIN_EXE_pst-pst-pst"))
        .args(args)
        .output()
        .unwrap()
}

#[test]
fn real_pst_is_opened_read_only_and_lists_real_folders() {
    let source = fixture();
    let before = fs::read(&source).unwrap();
    let source = source.to_str().unwrap();
    let info = run(&["info", source]);
    assert!(
        info.status.success(),
        "{}",
        String::from_utf8_lossy(&info.stderr)
    );
    let info: serde_json::Value = serde_json::from_slice(&info.stdout).unwrap();
    assert_eq!(info["format"], "unicode-pst");
    let folders = run(&["folders", source]);
    assert!(
        folders.status.success(),
        "{}",
        String::from_utf8_lossy(&folders.stderr)
    );
    let folders = String::from_utf8(folders.stdout).unwrap();
    assert!(folders.lines().any(|row| row.contains("Deleted Items")));
    let hits = run(&["search", source, "-q", "unmatched-7a8eebc3"]);
    assert!(
        hits.status.success(),
        "{}",
        String::from_utf8_lossy(&hits.stderr)
    );
    assert!(hits.stdout.is_empty());
    let overwrite = run(&["export", source, "--out", source]);
    assert!(!overwrite.status.success());
    assert_eq!(fs::read(source).unwrap(), before);
}

#[test]
fn unsupported_archive_is_an_error_not_fake_mail() {
    let output = run(&["messages", "missing.ost"]);
    assert!(!output.status.success());
    assert!(output.stdout.is_empty());
    assert!(String::from_utf8_lossy(&output.stderr).contains("OST and MSG are not read"));
}

#[test]
fn cli_reports_the_public_executable_version() {
    let output = run(&["--version"]);
    assert!(output.status.success());
    assert_eq!(
        String::from_utf8(output.stdout).unwrap().trim(),
        format!("pst-pst-pst {}", env!("CARGO_PKG_VERSION"))
    );
}
