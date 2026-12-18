#!/bin/sh
# Offline preview. Read the three helpers' arguments, never run the system
# OpenClash hooks, and leave the input subscription untouched.
set -eu
umask 077
if [ "$#" -ne 2 ] || [ -e "$2" ] || [ -L "$2" ]; then
  echo "Usage: MYRULES_CUSTOM_DIR=/path sh tests/render_openclash.sh INPUT NEW_OUTPUT" >&2
  exit 2
fi
work=$(mktemp -d)
cleanup_preview() {
  [ ! -f "$work/preview.sh" ] || unlink "$work/preview.sh"
  [ ! -f "$work/calls" ] || unlink "$work/calls"
  rmdir "$work"
}
trap cleanup_preview EXIT
export MYRULES_CUSTOM_DIR="${MYRULES_CUSTOM_DIR:-$work}"
export MYRULES_CALLS="$work/calls"
script="$(dirname "$0")/../openclash_overwrite.sh"
cat > "$work/preview.sh" <<'SH'
set -eu
LOG_TIP() { printf '%s\n' "$*" >&2; }
ruby_arr_head_add_file() { printf 'add\t%s\t%s\n' "$2" "$3" >> "$MYRULES_CALLS"; }
ruby_edit() { printf 'edit\t%s\t%s\n' "$2" "$3" >> "$MYRULES_CALLS"; }
ruby_merge_hash() { printf 'merge\t%s\t{%s}\n' "$2" "$3" >> "$MYRULES_CALLS"; }
SH
sed '/^\. \//d' "$script" >> "$work/preview.sh"
sh "$work/preview.sh" "$1"
ruby -ryaml -E UTF-8 - "$1" "$2" "$MYRULES_CALLS" <<'RUBY'
def read_yaml(path)
  raw = File.read(path)
  # Some valid Mihomo subscriptions use a bare :port. Treat only that scalar
  # as text in the replay copy. Never enable global Symbol deserialization.
  raw = raw.sub(/^external-controller:[ \t]*(:\d+)([ \t]*(?:#.*)?)\r?$/) do
    "external-controller: \"#{$1}\"#{$2}"
  end
  YAML.safe_load(raw, aliases: true)
end
begin
  source, target, calls = ARGV
  profile = read_yaml(source)
  File.foreach(calls) do |line|
    op, path, value = line.chomp.split("\t", 3)
    keys = path.scan(/\['([^']+)'\]/).flatten
    key = keys.pop
    hash = keys.inject(profile) { |h,k| h[k] ||= {} }
    # Decode the single-line literal hashes/arrays, never evaluate Ruby
    # from a subscription.
    case op
    when "add"
      hash[key] = (read_yaml(value).fetch("proxies") + hash.fetch(key, [])).uniq
    when "merge"
      (hash[key] ||= {}).merge!(YAML.safe_load(value.gsub("=>", ": ")))
    when "edit"
      hash[key] = YAML.safe_load(value.gsub("=>", ": "))
    end
  end
  File.open(target, File::WRONLY | File::CREAT | File::EXCL, 0600) { |f| f.write(YAML.dump(profile)) }
rescue StandardError => e
  abort "Could not preview OpenClash configuration (#{e.class})."
end
RUBY
