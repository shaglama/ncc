# Shared by the scripts here: the versions this project is pinned to, and LLVM.

# The Nitpick compiler: a commit of its main branch, and the SHA-256 of the
# LLVM IR it makes of itself, which is the same on every machine.
NITPICK_REPO=https://github.com/alternative-intelligence-cp/nitpick.git
NITPICK_COMMIT=2165e9add77dfcb881ee70b976468a9aaa153e56
NITPICK_IR_SHA256=820ee6253cfe4bed2972d26ae8a7d919dcf63b08515a592924347f57cb56213b

cd "$(dirname "$0")/.."

say() { printf '%s\n' "$*"; }
die() { say "$*" >&2; exit 1; }

# LLVM 20, under its versioned names or its plain ones.
llvm() {
    for name in "$1-20" "$1"; do
        if command -v "$name" >/dev/null 2>&1 &&
           "$name" --version 2>/dev/null | grep -Eq '(version|LLD) 20\.'; then
            printf '%s' "$name"
            return 0
        fi
    done
    die "LLVM 20's $1 is needed. Nitpick's INSTALL.md says where to get it."
}

# fetch_commit REPO COMMIT DIRECTORY -- just that commit, and check it's the one there.
fetch_commit() {
    if [ ! -d "$3/.git" ]; then
        mkdir -p "$3"
        git -C "$3" init -q
        git -C "$3" remote add origin "$1"
    fi
    if [ "$(git -C "$3" rev-parse -q --verify HEAD 2>/dev/null)" != "$2" ]; then
        git -C "$3" fetch -q --depth 1 origin "$2"
        git -C "$3" checkout -q --detach FETCH_HEAD
    fi
    [ "$(git -C "$3" rev-parse HEAD)" = "$2" ] || die "$3 is not at $2"
}

