// Runs a task's hidden tests with pytest inside Pyodide (Python compiled to WebAssembly).
// Lives in a Web Worker so a model's infinite loop can be stopped by terminating the worker.
importScripts("https://cdn.jsdelivr.net/pyodide/v0.28.0/full/pyodide.js");

const HARNESS = `
import json, os, shutil, sys
import xml.etree.ElementTree as ET
import pytest

def run_task(payload):
    d = json.loads(payload)
    root = "/work/" + d["id"]
    shutil.rmtree(root, ignore_errors=True)
    for sub in ("src", "tests"):
        for name, body in d[sub].items():
            path = os.path.join(root, sub, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                f.write(body)
    # Forget modules imported by earlier tasks so every run starts clean.
    for mod in list(sys.modules):
        f = getattr(sys.modules[mod], "__file__", None) or ""
        if f.startswith("/work/"):
            del sys.modules[mod]
    old_path, old_cwd = list(sys.path), os.getcwd()
    sys.path.insert(0, root + "/src")
    os.chdir(root)
    junit = root + "/junit.xml"
    try:
        pytest.main(["tests", "-q", "-p", "no:cacheprovider", "-o", "addopts=", "--junitxml=" + junit])
    finally:
        sys.path[:] = old_path
        os.chdir(old_cwd)
    passed = failed = errors = 0
    if os.path.exists(junit):
        for case in ET.parse(junit).getroot().iter("testcase"):
            if case.find("failure") is not None:
                failed += 1
            elif case.find("error") is not None:
                errors += 1
            elif case.find("skipped") is None:
                passed += 1
    return json.dumps({"passed": passed, "failed": failed, "errors": errors})
`;

const ready = (async () => {
  self.pyodide = await loadPyodide();
  await self.pyodide.loadPackage(["pytest", "sqlite3"]);
  self.pyodide.runPython(HARNESS);
  self.runTask = self.pyodide.globals.get("run_task");
})();

self.onmessage = async (e) => {
  try {
    await ready;
    if (e.data.type === "warmup") return self.postMessage({type: "ready"});
    const out = JSON.parse(self.runTask(JSON.stringify(e.data.task)));
    self.postMessage({type: "result", ...out});
  } catch (err) {
    self.postMessage({type: "error", message: String(err && err.message || err)});
  }
};
