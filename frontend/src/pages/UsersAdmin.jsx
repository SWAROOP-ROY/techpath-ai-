import { useEffect, useState } from "react";
import api from "../api";

export default function UsersAdmin() {
  const [users, setUsers] = useState([]);
  const [notif, setNotif] = useState({ title: "", message: "" });
  const [msg, setMsg] = useState("");

  async function loadUsers() {
    const { data } = await api.get("/admin/users");
    setUsers(data);
  }

  useEffect(() => {
    loadUsers();
  }, []);

  async function toggleStatus(u) {
    const next = u.status === "active" ? "inactive" : "active";
    await api.patch(`/admin/users/${u.user_id}`, { status: next });
    loadUsers();
  }

  async function sendAnnouncement(e) {
    e.preventDefault();
    await api.post("/admin/notifications", notif);
    setNotif({ title: "", message: "" });
    setMsg("Announcement sent to all students.");
  }

  return (
    <div className="container">
      <h2>Users &amp; Notifications</h2>
      {msg && <div className="alert alert-success">{msg}</div>}

      <div className="card" style={{ marginBottom: "1.25rem" }}>
        <h3 style={{ marginTop: 0 }}>Send Announcement to Students</h3>
        <form onSubmit={sendAnnouncement}>
          <div className="form-group">
            <label>Title</label>
            <input required value={notif.title} onChange={(e) => setNotif({ ...notif, title: e.target.value })} placeholder="NIMCET 2027 Registration Update" />
          </div>
          <div className="form-group">
            <label>Message</label>
            <textarea rows={2} required value={notif.message} onChange={(e) => setNotif({ ...notif, message: e.target.value })} />
          </div>
          <button type="submit" className="btn btn-primary btn-sm">Broadcast Notification</button>
        </form>
      </div>

      <div className="card table-wrap">
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Email</th>
              <th>Class / Stream</th>
              <th>Role</th>
              <th>Status</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.user_id}>
                <td><strong>{u.name}</strong></td>
                <td>{u.email}</td>
                <td>{u.class_std || "-"}</td>
                <td><span className="badge">{u.role}</span></td>
                <td>
                  <span className={`badge ${u.status === "active" ? "badge-ok" : "badge-warn"}`}>
                    {u.status}
                  </span>
                </td>
                <td>
                  {u.role !== "admin" && (
                    <button type="button" className="btn btn-outline btn-sm" onClick={() => toggleStatus(u)}>
                      {u.status === "active" ? "Deactivate" : "Reactivate"}
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
