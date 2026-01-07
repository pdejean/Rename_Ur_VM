# ur_vm.py
from __future__ import annotations

import os
import sys
from dataclasses import dataclass

from new_doc import update_vmx_content


def get_app_dir() -> str:
    """Dossier où se trouve le programme (.py ou .exe)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def find_first_vmx(app_dir: str) -> str | None:
    """Retourne le premier fichier .vmx trouvé dans le dossier."""
    try:
        for name in sorted(os.listdir(app_dir)):
            p = os.path.join(app_dir, name)
            if os.path.isfile(p) and name.lower().endswith(".vmx"):
                return p
    except Exception:
        pass
    return None


def is_windows_forbidden_name(name: str) -> bool:
    forbidden = '<>:"/\\|?*'
    return any(c in name for c in forbidden)


def build_root_dir_rename_plan(base_dir: str, old_base: str, new_base: str) -> list[tuple[str, str]]:
    """
    Renomme les dossiers à la racine dont le nom est :
    - exactement old_base
    - OU commence par old_base + "."
    Exemples :
      VM01            -> NEW
      VM01.vmrest.lck -> NEW.vmrest.lck
    """
    plan: list[tuple[str, str]] = []
    try:
        for name in os.listdir(base_dir):
            src = os.path.join(base_dir, name)
            if not os.path.isdir(src):
                continue

            if name == old_base:
                new_name = new_base
            elif name.startswith(old_base + "."):
                new_name = new_base + name[len(old_base):]
            else:
                continue

            dst = os.path.join(base_dir, new_name)
            plan.append((src, dst))
    except Exception:
        pass
    return plan


@dataclass
class RenamePlan:
    plan_files: list[tuple[str, str]]
    plan_dirs: list[tuple[str, str]]


@dataclass
class RenameResult:
    files_renamed: int
    dirs_renamed: int
    vmx_replacements: int


def make_plan(app_dir: str, old_base: str, new_base: str) -> RenamePlan:
    """
    Construit le plan de renommage :
    - fichiers old_base.* -> new_base.*
    - dossiers racine old_base / old_base.* -> new_base / new_base.*
    """
    names = [n for n in os.listdir(app_dir) if os.path.isfile(os.path.join(app_dir, n))]
    targets = [(n, os.path.splitext(n)[1]) for n in names if os.path.splitext(n)[0] == old_base]
    if not targets:
        raise FileNotFoundError(f"Aucun fichier '{old_base}.*' trouvé dans : {app_dir}")

    plan_files = [(os.path.join(app_dir, n), os.path.join(app_dir, new_base + ext)) for n, ext in targets]
    plan_dirs = build_root_dir_rename_plan(app_dir, old_base, new_base)

    return RenamePlan(plan_files=plan_files, plan_dirs=plan_dirs)


def validate_plan(plan: RenamePlan) -> None:
    """Vérifie collisions fichiers/dossiers avant exécution."""
    # collisions internes fichiers
    dsts = [dst for _, dst in plan.plan_files]
    if len(dsts) != len(set(dsts)):
        raise RuntimeError("Collision interne fichiers détectée (destinations dupliquées).")

    # collisions avec existants (fichiers)
    for src, dst in plan.plan_files:
        if os.path.exists(dst) and os.path.abspath(src) != os.path.abspath(dst):
            raise FileExistsError(f"Le fichier existe déjà : {os.path.basename(dst)}")

    # collisions dossiers
    for src, dst in plan.plan_dirs:
        if os.path.exists(dst) and os.path.abspath(dst) != os.path.abspath(src):
            raise FileExistsError(f"Le dossier existe déjà : {dst}")


def execute_rename(app_dir: str, old_base: str, new_base: str) -> RenameResult:
    """
    Exécute :
    1) renomme fichiers
    2) modifie le .vmx (sans .bak)
    3) renomme dossiers racine
    """
    plan = make_plan(app_dir, old_base, new_base)
    validate_plan(plan)

    # 1) renommer fichiers
    for src, dst in plan.plan_files:
        os.rename(src, dst)

    # 2) modifier le vmx renommé
    new_vmx_path = os.path.join(app_dir, f"{new_base}.vmx")
    res = update_vmx_content(new_vmx_path, old_base, new_base, make_backup=False)

    # 3) renommer dossiers racine
    for src, dst in plan.plan_dirs:
        os.rename(src, dst)

    return RenameResult(
        files_renamed=len(plan.plan_files),
        dirs_renamed=len(plan.plan_dirs),
        vmx_replacements=res.replacements,
    )
