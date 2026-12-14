# Preparación oculta del demo (la usa demo.tape). Se carga con `source` desde la raíz del repo.
export PS1='$ ' BASH_SILENCE_DEPRECATION_WARNING=1 NO_COLOR=1 GH_PAGER=cat
export LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8 GH_NO_UPDATE_NOTIFIER=1 GH_SPINNER_DISABLED=1
bind 'set input-meta on'; bind 'set output-meta on'; bind 'set convert-meta off'
REPO="$(pwd)"
cd "$(mktemp -d)" || return 1
cp "$REPO/assets/demo/demo-expedientes.toml" expedientes.toml
boletin-alertas() { uv run -q --project "$REPO" boletin-alertas "$@"; }
boletin-alertas --version >/dev/null
clear
