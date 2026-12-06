const tasks = [
  { slug: "formatting-line-limit", title: "Text wrapping with a line limit", area: "Formatting", summary: "Add opt-in truncation controls to Click's public text-wrapping helper while preserving existing output by default.", criteria: ["Calls without max_lines keep the current output.", "A positive line cap truncates with the configured placeholder.", "Styled text is measured by visible width and paragraph limits apply independently."], files: 2 },
  { slug: "exception-structured-data", title: "Expose exceptions as structured data", area: "Exceptions", summary: "Add a JSON-serializable mapping for ClickException that respects subclass formatting and exit codes.", criteria: ["Expose concrete exception type, message, and exit code.", "Respect overridden format_message() and exit_code.", "Do not mutate the exception or change show() output."], files: 2 },
  { slug: "parser-long-option-abbreviation", title: "Opt-in unique option abbreviations", area: "Parsing", summary: "Allow unique long-option prefixes when explicitly enabled, while keeping the default strict behavior.", criteria: ["Default parsing still rejects abbreviations.", "A unique prefix resolves to its registered option.", "Ambiguous prefixes raise NoSuchOption and report only matching options."], files: 2 },
  { slug: "open-file-create-parents", title: "Create parent directories for outputs", area: "File handling", summary: "Add an opt-in mode that creates missing parent directories for output files without changing read or stream behavior.", criteria: ["Write, append, and exclusive-create modes can create parents.", "Read-only mode does not create directories.", "Standard streams and atomic replacement keep their current behavior."], files: 2 },
  { slug: "meta-key-default", title: "Fallback for missing context metadata", area: "Context API", summary: "Add a default value for missing context metadata keys while distinguishing a missing key from a stored None.", criteria: ["Existing values pass through unchanged, including None.", "Missing keys return the supplied fallback.", "Missing keys without a default still raise KeyError."], files: 2 }
];
const list = document.getElementById("taskList");
const detail = document.getElementById("taskDetail");
const ownerRepo = "https://github.com/harshgaurav-ship-it/Hack2skill";
function show(task, button) {
  list.querySelectorAll(".task-button").forEach((item) => item.setAttribute("aria-pressed", String(item === button)));
  detail.replaceChildren();
  const kicker = document.createElement("div"); kicker.className = "detail-kicker"; kicker.textContent = `SAMPLE TASK / ${task.area.toUpperCase()}`;
  const title = document.createElement("h3"); title.textContent = task.title;
  const description = document.createElement("p"); description.textContent = task.summary;
  const heading = document.createElement("h4"); heading.textContent = "Acceptance criteria";
  const ul = document.createElement("ul"); task.criteria.forEach((line) => { const li=document.createElement("li"); li.textContent=line; ul.append(li); });
  const links = document.createElement("div"); links.className="detail-links";
  const instruction = document.createElement("a"); instruction.href=`${ownerRepo}/blob/main/samples/tasks/${task.slug}/instruction.md`; instruction.textContent="Read full instruction ↗";
  const folder = document.createElement("a"); folder.href=`${ownerRepo}/tree/main/samples/tasks/${task.slug}`; folder.textContent=`Inspect package (${task.files} feature test files) ↗`;
  links.append(instruction,folder); detail.append(kicker,title,description,heading,ul,links);
}
tasks.forEach((task,index)=>{const button=document.createElement("button");button.type="button";button.className="task-button";button.setAttribute("aria-pressed","false");button.setAttribute("role","listitem");const number=document.createElement("span");number.className="task-number";number.textContent=String(index+1).padStart(2,"0");const label=document.createElement("span");const title=document.createElement("strong");title.textContent=task.title;const small=document.createElement("small");small.textContent=task.area;label.append(title,small);const arrow=document.createElement("span");arrow.className="task-arrow";arrow.textContent="↗";button.append(number,label,arrow);button.addEventListener("click",()=>show(task,button));list.append(button);});
show(tasks[0],list.querySelector(".task-button"));
