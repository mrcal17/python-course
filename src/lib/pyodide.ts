export interface CaptureResult {
  output: string;
  error?: string;
}

export interface TestResult {
  passed: boolean;
  totalTests: number;
  passedTests: number;
  failedTests: { name: string; message: string }[];
  stdout: string;
}

export interface PyRuntime {
  runCapture(code: string): Promise<CaptureResult>;
  runTests(userCode: string, testCode: string): Promise<TestResult>;
}

interface PyodideInstance {
  runPythonAsync(code: string): Promise<unknown>;
  setStdout(options: { batched?: (s: string) => void; write?: (buf: Uint8Array) => number }): void;
  loadPackage(packages: string | string[]): Promise<void>;
  loadPackagesFromImports(code: string): Promise<void>;
  globals: {
    set(name: string, value: unknown): void;
    get(name: string): unknown;
  };
}

declare global {
  interface Window {
    loadPyodide?: (config: { indexURL: string }) => Promise<PyodideInstance>;
  }
}

const PYODIDE_VERSION = 'v0.26.4';
const PYODIDE_SCRIPT = `https://cdn.jsdelivr.net/pyodide/${PYODIDE_VERSION}/full/pyodide.js`;
const PYODIDE_INDEX = `https://cdn.jsdelivr.net/pyodide/${PYODIDE_VERSION}/full/`;

let cachedRuntime: PyRuntime | null = null;
let inflight: Promise<PyRuntime> | null = null;
let scriptPromise: Promise<void> | null = null;

function injectScript(): Promise<void> {
  if (scriptPromise) return scriptPromise;
  scriptPromise = new Promise<void>((resolve, reject) => {
    const existing = document.querySelector<HTMLScriptElement>(`script[src="${PYODIDE_SCRIPT}"]`);
    if (existing) {
      if (window.loadPyodide) {
        resolve();
        return;
      }
      existing.addEventListener('load', () => resolve());
      existing.addEventListener('error', () => reject(new Error('Failed to load Pyodide script')));
      return;
    }
    const script = document.createElement('script');
    script.src = PYODIDE_SCRIPT;
    script.async = true;
    script.onload = () => resolve();
    script.onerror = () => reject(new Error('Failed to load Pyodide script'));
    document.head.appendChild(script);
  });
  return scriptPromise;
}

const HARNESS = `
import io, contextlib, traceback

def __run_harness__(user_code, test_code):
    ns = {}
    buf = io.StringIO()
    failed = []
    passed_count = 0
    total = 0

    try:
        with contextlib.redirect_stdout(buf):
            exec(user_code, ns)
    except BaseException as e:
        return {
            "passed": False,
            "totalTests": 0,
            "passedTests": 0,
            "failedTests": [{"name": "<user code>", "message": f"{type(e).__name__}: {e}"}],
            "stdout": buf.getvalue(),
        }

    try:
        with contextlib.redirect_stdout(buf):
            exec(test_code, ns)
    except BaseException as e:
        return {
            "passed": False,
            "totalTests": 0,
            "passedTests": 0,
            "failedTests": [{"name": "<test code>", "message": f"{type(e).__name__}: {e}"}],
            "stdout": buf.getvalue(),
        }

    test_names = [k for k, v in ns.items() if k.startswith("test_") and callable(v)]
    total = len(test_names)

    for name in test_names:
        fn = ns[name]
        try:
            with contextlib.redirect_stdout(buf):
                fn()
            passed_count += 1
        except AssertionError as e:
            msg = str(e) if str(e) else "AssertionError"
            failed.append({"name": name, "message": msg if str(e) else "AssertionError"})
        except BaseException as e:
            failed.append({"name": name, "message": f"{type(e).__name__}: {e}"})

    return {
        "passed": len(failed) == 0 and total > 0,
        "totalTests": total,
        "passedTests": passed_count,
        "failedTests": failed,
        "stdout": buf.getvalue(),
    }

__harness_result__ = __run_harness__(__user_code__, __test_code__)
`;

async function buildRuntime(): Promise<PyRuntime> {
  await injectScript();
  if (!window.loadPyodide) {
    throw new Error('Pyodide failed to register loadPyodide on window');
  }
  const pyodide = await window.loadPyodide({ indexURL: PYODIDE_INDEX });

  // Preload numpy so numeric quizzes respond without a first-run delay.
  // Best-effort: never block runtime bootstrap on package fetch failures.
  await pyodide.loadPackage('numpy').catch(() => {});

  const ensurePackages = async (code: string): Promise<void> => {
    try {
      await pyodide.loadPackagesFromImports(code);
    } catch {
      // Unsupported packages (e.g. torch) will fail with ModuleNotFoundError
      // at runPythonAsync time with a clear message — that's the right signal.
    }
  };

  const runCapture = async (code: string): Promise<CaptureResult> => {
    await ensurePackages(code);
    let output = '';
    pyodide.setStdout({ batched: (s: string) => { output += s; } });
    try {
      await pyodide.runPythonAsync(code);
      return { output };
    } catch (e) {
      const error = e instanceof Error ? e.message : String(e);
      return { output, error };
    }
  };

  const runTests = async (userCode: string, testCode: string): Promise<TestResult> => {
    await ensurePackages(userCode + '\n' + testCode);
    pyodide.setStdout({ batched: () => {} });
    pyodide.globals.set('__user_code__', userCode);
    pyodide.globals.set('__test_code__', testCode);
    try {
      await pyodide.runPythonAsync(HARNESS);
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      return {
        passed: false,
        totalTests: 0,
        passedTests: 0,
        failedTests: [{ name: '<harness>', message: msg }],
        stdout: '',
      };
    }
    const proxy = pyodide.globals.get('__harness_result__') as {
      toJs(opts: { dict_converter: (entries: Iterable<[string, unknown]>) => unknown }): TestResult;
      destroy(): void;
    };
    try {
      const result = proxy.toJs({ dict_converter: Object.fromEntries });
      return result as TestResult;
    } finally {
      proxy.destroy();
    }
  };

  return { runCapture, runTests };
}

export function loadPy(): Promise<PyRuntime> {
  if (typeof window === 'undefined') {
    return Promise.reject(new Error('Pyodide can only run in the browser'));
  }
  if (cachedRuntime) return Promise.resolve(cachedRuntime);
  // Dedup concurrent first-load callers so we inject the script only once.
  if (inflight) return inflight;
  inflight = buildRuntime()
    .then((rt) => {
      cachedRuntime = rt;
      return rt;
    })
    .catch((err) => {
      inflight = null;
      scriptPromise = null;
      throw err;
    });
  return inflight;
}
