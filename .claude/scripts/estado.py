"""Foto del repositorio para el agente supervisor, que solo puede leer.

    uv run python .claude/scripts/estado.py

Escribe .supervisor/estado.md con Git, comprobaciones de fase, tests,
validacion de OpenSpec y determinismo. No modifica nada mas del repositorio.
"""

import filecmp
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / ".supervisor" / "estado.md"
TEMPLATE_COMMIT = "375fcfdf573390942056951fa72e8ab8d20cbf1e"  # commit clonado de la plantilla
CODE = ["kivora", "sql", "tests"]
DELIVERABLES = {
    1: ["docs/analysis.md", "CLAUDE.md", "docs/tickets/KIV-100.md",
        "openspec/config.yaml", "openspec/specs/daily-sales/spec.md"],
    2: ["docs/tickets/KIV-101.md"],
    3: [".claude/settings.json", "docs/report.md"],
    4: ["docs/report.md", "docs/tickets/KIV-101.md"],
    5: ["docs/tickets/KIV-102.md"],
    6: ["docs/review.md", "docs/report.md", "README.md"],
}


# Change de OpenSpec que corresponde a cada fase
CHANGES = {2: "add-customer-metrics", 5: "support-refunds-v2"}
ARTIFACTS = ["proposal.md", "design.md", "tasks.md", "specs"]


def sh(*args):
    env = {**os.environ, "PYTHONUTF8": "1"}
    p = subprocess.run(args, cwd=ROOT, env=env, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout + p.stderr).rstrip()


def git(*args):
    code, out = sh("git", "-c", "core.quotepath=false", *args)
    return out if code == 0 else ""


def lines(text):
    return [line for line in text.splitlines() if line.strip()]


def base_commit():
    if git("cat-file", "-t", TEMPLATE_COMMIT) == "commit":
        return TEMPLATE_COMMIT
    return lines(git("rev-list", "--max-parents=0", "HEAD"))[-1]


def changed(base, ref, paths):
    """Ficheros distintos entre base y ref (o el directorio de trabajo si ref es None)."""
    found = lines(git("diff", "--name-only", base, *([ref] if ref else []), "--", *paths))
    if ref is None:
        found += lines(git("ls-files", "--others", "--exclude-standard", "--", *paths))
    return found


def input_problems(base):
    problems = changed(base, None, ["deliveries"])
    for path in changed(base, None, ["data/inbox"]):
        parts = Path(path).parts  # data/inbox/<dia>/<fichero>
        originals = list(ROOT.glob("deliveries/*/" + "/".join(parts[2:])))
        current = ROOT / path
        if not (current.exists() and originals
                and filecmp.cmp(current, originals[0], shallow=False)):
            problems.append(path)
    return problems


def change_dir(name):
    """Carpeta del change, activo o archivado. None si no existe."""
    active = ROOT / "openspec" / "changes" / name
    if active.is_dir():
        return active
    archived = sorted((ROOT / "openspec" / "changes" / "archive").glob(f"*-{name}"))
    return archived[-1] if archived else None


def openspec_validate():
    exe = shutil.which("openspec")
    if not exe:
        return "No se encuentra el comando openspec."
    code, text = sh(exe, "validate", "--all", "--strict", "--no-interactive")
    return f"Codigo de salida: {code}\n{text[-3000:]}"


def pipeline_twice():
    with tempfile.TemporaryDirectory() as tmp:
        outs = [Path(tmp) / "a", Path(tmp) / "b"]
        for out in outs:
            code, text = sh(sys.executable, "-m", "kivora", "--inbox", "data/inbox",
                            "--reference", "data/reference", "--out", str(out))
            if code:
                return f"ALERTA: el pipeline termina con codigo {code}\n{text[-1500:]}"
        names = [sorted(p.name for p in out.iterdir() if p.suffix in (".csv", ".json"))
                 for out in outs]
        different = sorted(set(names[0]) ^ set(names[1]))
        different += [n for n in names[0] if n in names[1]
                      and (outs[0] / n).read_bytes() != (outs[1] / n).read_bytes()]
        result = f"ALERTA: difieren {different}" if different else "OK: dos ejecuciones identicas"
        return f"{result}\nFicheros: {', '.join(names[0])}"


def main():
    base = base_commit()
    tags = [n for n in range(1, 7) if git("tag", "-l", f"phase-{n}")]
    phase = min(max(tags, default=0) + 1, 6)
    checks = []

    def check(ok, name, detail="", bad="ALERTA"):
        checks.append(f"- {'OK' if ok else bad}: {name}" + (f" ({detail})" if detail else ""))

    bad_inputs = input_problems(base)
    check(not bad_inputs, "datos de entrada sin modificar", ", ".join(bad_inputs[:8]))

    ordered = tags == list(range(1, len(tags) + 1)) and all(
        sh("git", "merge-base", "--is-ancestor", f"phase-{a}", f"phase-{a + 1}")[0] == 0
        for a in tags[:-1])
    check(ordered, "tags phase-N en orden", ", ".join(f"phase-{n}" for n in tags) or "ninguno")

    ref = "phase-2" if 2 in tags else None
    early = changed(base, ref, CODE)
    check(not early, "sin cambios de codigo antes de cerrar la fase 2", ", ".join(early[:8]))

    if phase >= 2:
        until = "phase-2" if 2 in tags else "HEAD"
        n = len(lines(git("log", "--format=%h", until, "--",
                          f"openspec/changes/{CHANGES[2]}")))
        check(n >= 2, "change de KIV-101 con borrador y revision antes de phase-2",
              f"{n} commits", "ALERTA" if 2 in tags else "PENDIENTE")
    if phase >= 4:
        check("acceptance" in (ROOT / "tasks.py").read_text(encoding="utf-8"),
              "tarea acceptance en tasks.py", bad="PENDIENTE")
    if 4 in tags:
        after = lines(git("log", "--reverse", "--format=%H", "phase-4..HEAD", "--", *CODE))
        impact = lines(git("log", "--reverse", "--format=%H", "--",
                           f"openspec/changes/{CHANGES[5]}/proposal.md"))
        if after:
            ok = bool(impact) and impact[0] != after[0] and sh(
                "git", "merge-base", "--is-ancestor", impact[0], after[0])[0] == 0
            check(ok, "proposal.md (Impact) anterior al primer commit de codigo de KIV-102")
        else:
            check(bool(impact), "proposal.md de KIV-102 con commit", bad="PENDIENTE")

    for n in range(1, phase + 1):
        for path in DELIVERABLES[n]:
            check((ROOT / path).exists(), f"fase {n}: existe {path}", bad="PENDIENTE")
    for n, name in CHANGES.items():
        if n > phase:
            continue
        folder = change_dir(name)
        for item in ARTIFACTS:
            check(bool(folder) and (folder / item).exists(),
                  f"fase {n}: existe {item} en {name}", bad="PENDIENTE")
        close = 4 if n == 2 else 5  # fase en la que el change tiene que quedar archivado
        if phase >= close:
            check(bool(folder) and folder.parent.name == "archive", f"{name} archivado",
                  bad="ALERTA" if close in tags else "PENDIENTE")
    sessions = [p for p in (ROOT / "docs" / "sessions").glob("*") if p.is_file()]
    checks.append(f"- INFO: sesiones exportadas: {len(sessions)} de 3 como minimo")

    total = len(lines(git("log", "--format=%h", f"{base}..HEAD")))
    agent = len(lines(git("log", "-i", "--grep=Co-Authored-By", "--format=%h", f"{base}..HEAD")))
    checks.append(f"- INFO: commits propios: {total}, con Co-Authored-By: {agent}")

    _, tests = sh(sys.executable, "tasks.py", "test")
    acceptance = "Todavia no existe."
    if "acceptance" in (ROOT / "tasks.py").read_text(encoding="utf-8"):
        code, text = sh(sys.executable, "tasks.py", "acceptance")
        acceptance = f"Codigo de salida: {code}\n{text[-3000:]}"

    def block(text):
        return ["```text", text or "(vacio)", "```", ""]

    report = [
        f"# Estado: {datetime.now():%Y-%m-%d %H:%M}", "",
        f"Fase actual segun los tags: {phase}" + (" (entrega cerrada)" if 6 in tags else ""),
        f"Rama: {git('branch', '--show-current')}", "",
        "Que un fichero exista no significa que este completo.", "",
        "## Comprobaciones", *checks, "",
        "## Commits recientes", *block(git("log", "-25", "--date=short",
                                          "--format=%h %ad %d %s")),
        "## Cambios sin commit", *block(git("status", "--short")),
        "## Tests", *block(tests[-4000:]),
        "## Acceptance", *block(acceptance),
        "## OpenSpec (validate --all --strict)", *block(openspec_validate()),
        "## Determinismo", *block(pipeline_twice()),
    ]
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(report), encoding="utf-8", newline="\n")
    print(f"Escrito {OUT.relative_to(ROOT)}. Fase {phase}.")
    for line in checks:
        if line.startswith("- ALERTA"):
            print(line[2:])
    return 0


if __name__ == "__main__":
    sys.exit(main())
