"use strict";
const byId = id => document.getElementById(id);
const query = byId("query"), results = byId("results");
byId("searchbox").hidden = false;
function search() {
  results.replaceChildren();
  const terms = query.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
  if (!terms.length) { byId("status").textContent = ""; return; }
  const hits = window.docSections.filter(row => terms.every(t =>
    [row[0], row[1], row[3]].join(" ").toLowerCase().includes(t)));
  for (const [page, heading, path] of hits) {
    const li = document.createElement("li"), a = document.createElement("a");
    a.href = document.querySelector("nav").dataset.root + path;
    a.textContent = page === heading ? page : page + ": " + heading;
    li.append(a); results.append(li);
  }
  byId("status").textContent = hits.length ? hits.length + " matching sections" : "No matching sections";
}
query.addEventListener("input", search);
query.addEventListener("keydown", e => {
  if (e.key === "Escape") { query.value = ""; search(); }
  if (e.key === "ArrowDown" && results.firstChild) { e.preventDefault(); results.firstChild.firstChild.focus(); }
});
const examples = {
  "Inspect archive": "info archive.pst", "List folders": "folders archive.pst",
  "List messages": "messages archive.pst --folder /Inbox --limit 20",
  "Search mail": 'search archive.pst --query "invoice" --limit 20',
  "Extract one": "extract archive.pst --message-id 2097188 --out message.json",
  "Export matches": 'export archive.pst --query "invoice" --out invoices.jsonl'
};
const mail = [
  {id:2097188,folder:"/Inbox",subject:"Demo invoice",sender:"ada@example.invalid",body:"Invoice for three envelopes."},
  {id:2097220,folder:"/Inbox",subject:"Archive tips",sender:"lee@example.invalid",body:"Keep a closed copy."},
  {id:2097252,folder:"/Sent",subject:"Re: demo invoice",sender:"cat@example.invalid",body:"Received!"}
];
const outputs = new Set();
function simulate(line) {
  const tokens = (line.match(/"[^"]*"|'[^']*'|[^\s"']+|["']/g) || []);
  if(tokens.some(t=>t==='"'||t==="'")) return "Unclosed quote.";
  const [bin, op, file, ...args] = tokens.map(t=>t.replace(/^(["'])(.*)\1$/, "$2"));
  const allowed = {info:[],folders:[],messages:["folder","limit"],search:["folder","query","limit"],extract:["message-id","out"],export:["folder","query","out"]};
  if(bin!=="pst-pst-pst" || !Object.hasOwn(allowed,op) || file!=="archive.pst") return "Use pst-pst-pst and the fictional archive.pst. Choose an example to start.";
  const opts = Object.create(null);
  for(let i=0;i<args.length;i+=2){
    const k=args[i].slice(2), v=args[i+1];
    if(!args[i].startsWith("--") || !allowed[op].includes(k) || !v || v.startsWith("--") || k in opts) return "Unsupported option or missing value: "+args[i];
    opts[k]=v;
  }
  if(op==="info") return "Fictional Unicode archive: 2 folders, 3 messages.";
  if(op==="folders") return "/Inbox\n/Sent";
  if(op==="search" && !opts.query) return "Supply --query.";
  if(opts.limit && !/^\d+$/.test(opts.limit)) return "Use a nonnegative integer for --limit.";
  let rows=mail.filter(m=>(!opts.folder || m.folder===opts.folder) && [m.subject,m.sender,m.body].some(x=>x.toLowerCase().includes((opts.query||"").toLowerCase())));
  if(op==="extract" || op==="export"){
    if(!opts.out) return "Supply a fictional --out filename.";
    if(outputs.has(opts.out)) return "Refusing to overwrite an existing demo output.";
    if(op==="extract") rows=mail.filter(m=>String(m.id)===opts["message-id"]);
    if(op==="extract" && !rows.length) return "No such sample message ID.";
    outputs.add(opts.out);
    return "In-memory preview of "+opts.out+":\n"+rows.map(x=>JSON.stringify(x)).join("\n");
  }
  return rows.slice(0,Number(opts.limit??rows.length)).map(m=>m.id+"  "+m.folder+"  "+m.subject).join("\n") || "No matches.";
}
if(byId("lab")){
  byId("lab").hidden=false;
  for(const name of Object.keys(examples)) byId("task").add(new Option(name,name));
  const select=()=>{byId("command").value="pst-pst-pst "+examples[byId("task").value];};
  byId("task").addEventListener("change",select); select();
  byId("terminal").addEventListener("submit",e=>{e.preventDefault();byId("output").textContent=simulate(byId("command").value);});
  byId("reset").addEventListener("click",()=>{outputs.clear();byId("task").selectedIndex=0;select();byId("output").textContent="Demo reset.";});
}
