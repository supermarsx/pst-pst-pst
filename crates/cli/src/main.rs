#![forbid(unsafe_code)]

use clap::{Parser, Subcommand};
use outlook_pst::{
    ltp::prop_context::PropertyValue,
    messaging::store::{Store, UnicodeStore},
    ndb::node_id::NodeId,
    UnicodePstFile,
};
use serde::Serialize;
use std::{
    collections::HashSet,
    error::Error,
    fs::{File, OpenOptions},
    io::{self, BufWriter, Write},
    path::PathBuf,
    rc::Rc,
};

type Result<T> = std::result::Result<T, Box<dyn Error>>;

#[derive(Parser)]
#[command(
    name = "pst-pst-pst",
    version,
    about = "Read, search and export mail from Unicode Outlook PST archives"
)]
struct Cli {
    #[command(subcommand)]
    command: Command,
}

#[derive(Subcommand)]
enum Command {
    /// Show the archive name and size.
    Info { source: PathBuf },
    /// List folders as JSON lines.
    Folders { source: PathBuf },
    /// List messages as JSON lines.
    Messages {
        source: PathBuf,
        #[arg(long)]
        folder: Option<String>,
        #[arg(long)]
        limit: Option<usize>,
    },
    /// Search the subject, sender and plain-text body (case-insensitive).
    Search {
        source: PathBuf,
        #[arg(short, long)]
        query: String,
        #[arg(long)]
        folder: Option<String>,
        #[arg(long)]
        limit: Option<usize>,
    },
    /// Save a single message (including its plain-text body) as JSON to a new file.
    Extract {
        source: PathBuf,
        #[arg(long, value_parser = parse_node_id)]
        message_id: u32,
        #[arg(short, long)]
        out: PathBuf,
    },
    /// Save matching messages and their text bodies as JSON lines to a new file.
    Export {
        source: PathBuf,
        #[arg(short, long)]
        out: PathBuf,
        #[arg(long)]
        folder: Option<String>,
        #[arg(short, long)]
        query: Option<String>,
        #[arg(long)]
        limit: Option<usize>,
    },
}

fn parse_node_id(value: &str) -> std::result::Result<u32, std::num::ParseIntError> {
    if let Some(value) = value.strip_prefix("0x") {
        u32::from_str_radix(value, 16)
    } else {
        value.parse()
    }
}

#[derive(Serialize)]
struct MessageRow<'a> {
    id: u32,
    folder: &'a str,
    subject: Option<String>,
    sender: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    body: Option<String>,
}

fn text(value: Option<&PropertyValue>, subject: bool) -> Option<String> {
    match value? {
        PropertyValue::Unicode(value) => {
            let buffer = value.buffer();
            let start = usize::from(subject && buffer.first() == Some(&1) && buffer.len() >= 2) * 2;
            Some(
                String::from_utf16_lossy(&buffer[start..])
                    .trim_end_matches('\0')
                    .to_owned(),
            )
        }
        // String8 needs the message codepage. Do not silently mojibake non-ASCII text.
        PropertyValue::String8(value) if value.buffer().is_ascii() => {
            let buffer = value.buffer();
            let start = usize::from(subject && buffer.first() == Some(&1) && buffer.len() >= 2) * 2;
            Some(
                String::from_utf8_lossy(&buffer[start..])
                    .trim_end_matches('\0')
                    .to_owned(),
            )
        }
        _ => None,
    }
}

fn line(out: &mut dyn Write, data: &impl Serialize) -> Result<()> {
    serde_json::to_writer(&mut *out, data)?;
    out.write_all(b"\n")?;
    Ok(())
}

struct Scan<'a> {
    out: &'a mut dyn Write,
    folder_filter: Option<&'a str>,
    query: Option<String>,
    limit: usize,
    folders_only: bool,
    include_body: bool,
    message_id: Option<u32>,
}

fn walk(store: &dyn Store, scan: &mut Scan<'_>) -> Result<usize> {
    let root = store.properties().ipm_sub_tree_entry_id()?;
    let mut stack = vec![(root, String::new(), 0usize)];
    let mut seen = HashSet::new();
    let mut hits = 0;
    while let Some((entry, parent, depth)) = stack.pop() {
        if hits >= scan.limit {
            break;
        }
        if depth > 256 {
            return Err("PST folder tree exceeds 256 levels".into());
        }
        let folder = store.open_folder(&entry)?;
        let name = folder.properties().display_name()?;
        let path = if depth == 0 {
            "/".to_owned()
        } else {
            format!("{}/{name}", parent.trim_end_matches('/'))
        };
        if scan.folders_only {
            line(scan.out, &serde_json::json!({"path": path, "name": name}))?;
        } else if scan.folder_filter.is_none_or(|value| value == path) {
            if let Some(table) = folder.contents_table() {
                for row in table.rows_matrix() {
                    let id = u32::from(row.id());
                    if scan.message_id.is_some_and(|wanted| wanted != id) {
                        continue;
                    }
                    let message = store.open_message(
                        &store.properties().make_entry_id(NodeId::from(id))?,
                        Some(&[0x0037, 0x0C1A, 0x0C1F, 0x1000]),
                    )?;
                    let props = message.properties();
                    let subject = text(props.get(0x0037), true);
                    let sender =
                        text(props.get(0x0C1F), false).or_else(|| text(props.get(0x0C1A), false));
                    let body = text(props.get(0x1000), false);
                    if let Some(query) = &scan.query {
                        if ![subject.as_deref(), sender.as_deref(), body.as_deref()]
                            .into_iter()
                            .flatten()
                            .any(|value| value.to_lowercase().contains(query))
                        {
                            continue;
                        }
                    }
                    line(
                        scan.out,
                        &MessageRow {
                            id,
                            folder: &path,
                            subject,
                            sender,
                            body: if scan.include_body { body } else { None },
                        },
                    )?;
                    hits += 1;
                    if hits >= scan.limit {
                        break;
                    }
                }
            }
        }
        if let Some(table) = folder.hierarchy_table() {
            for row in table.rows_matrix() {
                let id = u32::from(row.id());
                if !seen.insert(id) {
                    return Err("PST folder tree contains a repeated node".into());
                }
                stack.push((
                    store.properties().make_entry_id(NodeId::from(id))?,
                    path.clone(),
                    depth + 1,
                ));
            }
        }
    }
    Ok(hits)
}

fn run(command: Command) -> Result<()> {
    let mut out = BufWriter::new(io::stdout().lock());
    let mut scan = Scan {
        out: &mut out,
        folder_filter: None,
        query: None,
        limit: usize::MAX,
        folders_only: false,
        include_body: false,
        message_id: None,
    };
    let source = match &command {
        Command::Info { source }
        | Command::Folders { source }
        | Command::Messages { source, .. }
        | Command::Search { source, .. }
        | Command::Extract { source, .. }
        | Command::Export { source, .. } => source,
    };
    if !source
        .extension()
        .and_then(|v| v.to_str())
        .is_some_and(|v| v.eq_ignore_ascii_case("pst"))
    {
        return Err("Only Unicode .pst archives are supported; OST and MSG are not read".into());
    }
    let file = File::open(source)?;
    let bytes = file.metadata()?.len();
    // open_store can request a writable handle. Only pass a read-only File to the provider.
    let pst = UnicodePstFile::read_from(Box::new(file))
        .map_err(|error| io::Error::other(format!("Cannot read Unicode PST: {error}")))?;
    let store = UnicodeStore::read(Rc::new(pst))?;
    let mut destination = None;
    match &command {
        Command::Info { .. } => {
            line(
                scan.out,
                &serde_json::json!({"name": store.properties().display_name()?, "bytes": bytes, "format": "unicode-pst"}),
            )?;
            return Ok(out.flush()?);
        }
        Command::Folders { .. } => scan.folders_only = true,
        Command::Messages { folder, limit, .. } => {
            scan.folder_filter = folder.as_deref();
            scan.limit = limit.unwrap_or(usize::MAX);
        }
        Command::Search {
            query,
            folder,
            limit,
            ..
        } => {
            scan.folder_filter = folder.as_deref();
            scan.limit = limit.unwrap_or(usize::MAX);
            scan.query = Some(query.trim().to_lowercase());
        }
        Command::Extract {
            message_id, out, ..
        } => {
            scan.message_id = Some(*message_id);
            scan.include_body = true;
            scan.limit = 1;
            destination = Some(out);
        }
        Command::Export {
            query,
            folder,
            limit,
            out,
            ..
        } => {
            scan.folder_filter = folder.as_deref();
            scan.limit = limit.unwrap_or(usize::MAX);
            scan.query = query.as_ref().map(|value| value.trim().to_lowercase());
            scan.include_body = true;
            destination = Some(out);
        }
    }
    if scan.query.as_deref() == Some("") {
        return Err("Search query cannot be empty".into());
    }
    if let Some(path) = destination {
        if scan.message_id.is_some() {
            let mut message = Vec::new();
            scan.out = &mut message;
            if walk(store.as_ref(), &mut scan)? == 0 {
                return Err("Message ID not found in this archive".into());
            }
            OpenOptions::new()
                .write(true)
                .create_new(true)
                .open(path)?
                .write_all(&message)?;
        } else {
            let file = OpenOptions::new().write(true).create_new(true).open(path)?;
            let mut writer = BufWriter::new(file);
            scan.out = &mut writer;
            let result = walk(store.as_ref(), &mut scan).and_then(|_| Ok(writer.flush()?));
            drop(writer);
            if let Err(error) = result {
                // Leave a partial output in place on error so we never delete a replaced path.
                return Err(
                    format!("Export did not finish; output may be partial: {error}").into(),
                );
            }
        }
    } else {
        walk(store.as_ref(), &mut scan)?;
        out.flush()?;
    }
    Ok(())
}

fn main() {
    if let Err(error) = run(Cli::parse().command) {
        if error
            .downcast_ref::<io::Error>()
            .is_some_and(|error| error.kind() == io::ErrorKind::BrokenPipe)
        {
            return;
        }
        eprintln!("pst-pst-pst: {error}");
        std::process::exit(1);
    }
}
