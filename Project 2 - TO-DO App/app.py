from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

# Temporary in-memory storage
tasks = []
task_id = 1

@app.route("/")
def index():
    filter_by = request.args.get("filter", "all")

    if filter_by == "completed":
        filtered = [t for t in tasks if t["completed"]]
    elif filter_by == "active":
        filtered = [t for t in tasks if not t["completed"]]
    else:
        filtered = tasks

    return render_template("index.html", tasks=filtered, filter_by=filter_by)

@app.route("/add", methods=["POST"])
def add_task():
    global task_id
    title = request.form.get("title")
    priority = request.form.get("priority", "Medium")
    deadline = request.form.get("deadline")

    if title:
        tasks.append({
            "id": task_id,
            "title": title,
            "priority": priority,
            "deadline": deadline,
            "completed": False
        })
        task_id += 1
    return redirect(url_for("index"))

@app.route("/complete/<int:task_id>")
def complete_task(task_id):
    for task in tasks:
        if task["id"] == task_id:
            task["completed"] = True
            break
    return redirect(url_for("index"))

@app.route("/delete/<int:task_id>")
def delete_task(task_id):
    global tasks
    tasks = [t for t in tasks if t["id"] != task_id]
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(debug=True)
