require 'json'
require 'fileutils'
require 'time'

# Mirrors: backend/scripts/rebuild_validation_cache.py
# Run from backend_ruby/ directory:
#   ruby scripts/rebuild_validation_cache.rb

backend_root = File.expand_path('..', __dir__)
cache_file   = File.join(backend_root, '.cache', 'validation.json')

FileUtils.mkdir_p(File.dirname(cache_file))

payload = {
  version:    1,
  rebuilt_at: Time.now.utc.iso8601(9)
}

File.write(cache_file, JSON.pretty_generate(payload))
puts "Rebuilt validation cache: #{cache_file}"
