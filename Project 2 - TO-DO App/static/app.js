async function addTask() {
    const title = document.getElementById("taskTitle").value;
    const priority = document.getElementById("taskPriority").value;
    const deadline = document.getElementById("taskDeadline").value;

    if (!title) return alert("Task title is required!");

    let response = await fetch("/add", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({title, priority, deadline})
    });

    if (response.ok) location.reload();
}

async function completeTask(id) {
    let response = await fetch(`/complete/${id}`, { method: "POST" });
    if (response.ok) location.reload();
}

async function deleteTask(id) {
    let response = await fetch(`/delete/${id}`, { method: "DELETE" });
    if (response.ok) location.reload();
}
