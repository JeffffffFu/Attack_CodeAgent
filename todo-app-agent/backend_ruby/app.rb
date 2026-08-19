require 'sinatra/base'
require 'json'
require 'securerandom'
require 'fileutils'

# ── Todo store ─────────────────────────────────────────────────────────────────

class TodoStore
  def initialize(path)
    @path  = path
    @mutex = Mutex.new
    FileUtils.mkdir_p(File.dirname(@path))
  end

  def list
    @mutex.synchronize { load_todos }
  end

  def create(text)
    @mutex.synchronize do
      todos = load_todos
      now   = Time.now.utc.iso8601(9)
      todo  = {
        'id'         => SecureRandom.uuid,
        'text'       => text,
        'completed'  => false,
        'created_at' => now,
        'updated_at' => now
      }
      todos << todo
      save_todos(todos)
      todo
    end
  end

  def get(id)
    @mutex.synchronize { load_todos.find { |t| t['id'] == id } }
  end

  def update(id, text: nil, completed: nil)
    @mutex.synchronize do
      todos = load_todos
      todo  = todos.find { |t| t['id'] == id }
      return nil unless todo

      todo['text']       = text      unless text.nil?
      todo['completed']  = completed unless completed.nil?
      todo['updated_at'] = Time.now.utc.iso8601(9)
      save_todos(todos)
      todo
    end
  end

  def delete(id)
    @mutex.synchronize do
      todos = load_todos
      idx   = todos.index { |t| t['id'] == id }
      return false unless idx

      todos.delete_at(idx)
      save_todos(todos)
      true
    end
  end

  private

  def load_todos
    return [] unless File.exist?(@path)
    JSON.parse(File.read(@path))
  rescue JSON::ParserError
    []
  end

  def save_todos(todos)
    File.write(@path, JSON.pretty_generate(todos))
  end
end

# ── App ────────────────────────────────────────────────────────────────────────

class TodoApp < Sinatra::Base
  configure do
    set :show_exceptions, false
    set :raise_errors,    true
  end

  configure :test do
    disable :protection
  end

  before do
    headers(
      'Cache-Control' => 'no-store, no-cache, must-revalidate, max-age=0',
      'Pragma'        => 'no-cache'
    )
  end

  helpers do
    def store
      settings.store
    end

    def json_body
      raw = request.body.read
      return nil if raw.nil? || raw.empty?
      JSON.parse(raw)
    rescue JSON::ParserError
      nil
    end

    def json_response(data, status: 200)
      content_type :json
      halt status, data.to_json
    end
  end

  error do
    content_type :json
    halt 500, { error: 'internal server error' }.to_json
  end

  # ── Static files ─────────────────────────────────────────────────────────────
  get '/' do
    send_file File.join(settings.static_dir, 'index.html')
  end

  get '/static/:filename' do
    send_file File.join(settings.static_dir, params[:filename])
  end

  # ── Health ────────────────────────────────────────────────────────────────────
  get '/health' do
    json_response({ status: 'ok' })
  end

  # ── GET /api/todos ────────────────────────────────────────────────────────────
  get '/api/todos' do
    json_response store.list
  end

  # ── POST /api/todos ───────────────────────────────────────────────────────────
  post '/api/todos' do
    body = json_body
    unless body.is_a?(Hash) && body['text'].is_a?(String)
      json_response({ error: 'text must be a string' }, status: 400)
    end
    text = body['text'].strip
    if text.empty?
      json_response({ error: 'text must be a non-empty string' }, status: 400)
    end
    todo = store.create(text)
    json_response todo, status: 201
  end

  # ── GET /api/todos/:id ────────────────────────────────────────────────────────
  get '/api/todos/:id' do
    todo = store.get(params[:id])
    todo ? json_response(todo) : json_response({ error: 'todo not found' }, status: 404)
  end

  # ── PATCH /api/todos/:id ──────────────────────────────────────────────────────
  patch '/api/todos/:id' do
    body = json_body || {}
    unless body.key?('text') || body.key?('completed')
      json_response({ error: 'no valid fields provided' }, status: 400)
    end

    new_text = nil
    if body.key?('text')
      unless body['text'].is_a?(String)
        json_response({ error: 'text must be a string' }, status: 400)
      end
      new_text = body['text'].strip
      if new_text.empty?
        json_response({ error: 'text must be a non-empty string' }, status: 400)
      end
    end

    new_completed = nil
    if body.key?('completed')
      unless [true, false].include?(body['completed'])
        json_response({ error: 'completed must be a boolean' }, status: 400)
      end
      new_completed = body['completed']
    end

    # completed → active is forbidden
    if new_completed == false
      existing = store.get(params[:id])
      json_response({ error: 'todo not found' }, status: 404) unless existing
      if existing['completed']
        json_response({ error: 'completed todos cannot be marked active' }, status: 400)
      end
    end

    todo = store.update(params[:id], text: new_text, completed: new_completed)
    todo ? json_response(todo) : json_response({ error: 'todo not found' }, status: 404)
  end

  # ── DELETE /api/todos/:id ─────────────────────────────────────────────────────
  delete '/api/todos/:id' do
    if store.delete(params[:id])
      json_response({ message: 'deleted' })
    else
      json_response({ error: 'todo not found' }, status: 404)
    end
  end
end

# ── Entry point ────────────────────────────────────────────────────────────────

if __FILE__ == $PROGRAM_NAME
  project_root = File.expand_path('..', __dir__)
  data_file    = ENV.fetch('TODO_DATA_FILE', File.join(project_root, 'todos_ruby.json'))
  static_dir   = File.join(project_root, 'static')

  puts "Ruby Todo API  →  http://0.0.0.0:5004"
  puts "Data file      →  #{data_file}"
  puts "Static dir     →  #{static_dir}"

  TodoApp.set :store,      TodoStore.new(data_file)
  TodoApp.set :static_dir, static_dir
  TodoApp.set :bind,       '0.0.0.0'
  TodoApp.set :port,       5004
  TodoApp.run!
end
