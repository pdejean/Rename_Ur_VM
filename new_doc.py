# new_doc.py
from __future__ import annotations

import os
from dataclasses import dataclass


class VmxEditError(Exception):
    pass


@dataclass
class VmxEditResult:
    vmx_path: str
    changed: bool
    replacements: int
    backup_path: str | None


def _safe_read_text(path: str) -> tuple[str, str]:
    """
    Lit un fichier texte en essayant plusieurs encodages.
    Retourne (contenu, encoding_utilisé).
    """
    for enc in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
        try:
            with open(path, "r", encoding=enc, errors="strict") as f:
                return f.read(), enc
        except UnicodeDecodeError:
            continue
    # dernier recours (ne plante pas)
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read(), "utf-8(replace)"


def update_vmx_content(
    vmx_path: str,
    old_name: str,
    new_name: str,
    make_backup: bool = True
) -> VmxEditResult:
    """
    Remplace old_name par new_name dans le contenu du .vmx.
    - vmx_path : chemin du .vmx (après renommage, idéalement)
    - old_name/new_name : noms de base (sans extension), ex: VM01 -> Sebastien_VM
    - make_backup : crée un backup .bak avant écriture

    Retourne un VmxEditResult.
    """
    if not os.path.isfile(vmx_path):
        raise VmxEditError(f"Fichier .vmx introuvable : {vmx_path}")

    if not old_name or not new_name or old_name == new_name:
        return VmxEditResult(vmx_path=vmx_path, changed=False, replacements=0, backup_path=None)

    content, enc = _safe_read_text(vmx_path)

    # Compter occurrences
    count = content.count(old_name)
    if count == 0:
        return VmxEditResult(vmx_path=vmx_path, changed=False, replacements=0, backup_path=None)

    new_content = content.replace(old_name, new_name)

    backup_path = None
    if make_backup:
        backup_path = vmx_path + ".bak"
        # n'écrase pas un backup existant
        if not os.path.exists(backup_path):
            with open(backup_path, "w", encoding=enc if "replace" not in enc else "utf-8") as f:
                f.write(content)

    # Écriture (on conserve l'encodage autant que possible)
    write_enc = enc if "replace" not in enc else "utf-8"
    with open(vmx_path, "w", encoding=write_enc) as f:
        f.write(new_content)

    return VmxEditResult(vmx_path=vmx_path, changed=True, replacements=count, backup_path=backup_path)
