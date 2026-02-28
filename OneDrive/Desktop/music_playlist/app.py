from flask import Flask, render_template, request, redirect, url_for, send_file
from pymongo import MongoClient
from bson.objectid import ObjectId
import json
import io
from werkzeug.utils import secure_filename
import os

app = Flask(__name__)

# MongoDB Atlas connection
client = MongoClient("mongodb://localhost:27017")
db = client["music_app"]
playlists_collection = db["playlists"]

# Upload folder config
UPLOAD_FOLDER = "static/uploads"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Ensure upload folder exists
if not os.path.exists(app.config["UPLOAD_FOLDER"]):
    os.makedirs(app.config["UPLOAD_FOLDER"])

# Helper to check allowed file extensions
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Home page - show all playlists
@app.route("/")
def index():
    playlists = list(playlists_collection.find())
    return render_template("index.html", playlists=playlists)

# Add new playlist (with optional image)
@app.route("/add_playlist", methods=["POST"])
def add_playlist():
    name = request.form.get("playlistName")
    file = request.files.get("playlistImage")
    image_filename = None

    if file and file.filename != "" and allowed_file(file.filename):
        image_filename = secure_filename(file.filename)
        file.save(os.path.join(app.config["UPLOAD_FOLDER"], image_filename))

    if name:
        playlist_data = {"name": name, "songs": []}
        if image_filename:
            playlist_data["image"] = image_filename
        playlists_collection.insert_one(playlist_data)

    return redirect("/")

# Add song to playlist (with optional image)
@app.route("/add_song/<playlist_id>", methods=["POST"])
def add_song(playlist_id):
    title = request.form.get("title")
    artist = request.form.get("artist")
    file = request.files.get("songImage")
    image_filename = None

    if file and file.filename != "" and allowed_file(file.filename):
        image_filename = secure_filename(file.filename)
        file.save(os.path.join(app.config["UPLOAD_FOLDER"], image_filename))

    if title and artist:
        song_data = {"title": title, "artist": artist}
        if image_filename:
            song_data["image"] = image_filename
        playlists_collection.update_one(
            {"_id": ObjectId(playlist_id)},
            {"$push": {"songs": song_data}}
        )

    return redirect("/")

# View a single playlist (shareable link)
@app.route("/playlist/<playlist_id>")
def view_playlist(playlist_id):
    playlist = playlists_collection.find_one({"_id": ObjectId(playlist_id)})
    if playlist:
        return render_template("index.html", playlists=[playlist])
    return "Playlist not found"

# Export playlist as JSON
@app.route("/export_playlist/<playlist_id>")
def export_playlist(playlist_id):
    playlist = playlists_collection.find_one({"_id": ObjectId(playlist_id)})
    if playlist:
        playlist["_id"] = str(playlist["_id"])
        json_data = json.dumps(playlist, indent=4)
        return send_file(
            io.BytesIO(json_data.encode()),
            mimetype="application/json",
            as_attachment=True,
            download_name=f"{playlist['name']}.json"
        )
    return "Playlist not found"

# Import playlist from JSON
@app.route("/import_playlist", methods=["POST"])
def import_playlist():
    if "file" not in request.files:
        return redirect("/")
    file = request.files["file"]
    if file and file.filename.endswith(".json"):
        data = json.load(file)
        if "_id" in data:
            data.pop("_id")
        playlists_collection.insert_one(data)
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)
