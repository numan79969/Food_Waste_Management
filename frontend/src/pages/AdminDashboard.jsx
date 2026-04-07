import { useCallback, useEffect, useMemo, useState } from "react";

import api, { extractApiError } from "../api/client";

export default function AdminDashboard() {
  const [pendingUsers, setPendingUsers] = useState([]);
  const [allUsers, setAllUsers] = useState([]);
  const [volunteers, setVolunteers] = useState([]);
  const [approvedRequests, setApprovedRequests] = useState([]);
  const [categories, setCategories] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [auditLogs, setAuditLogs] = useState([]);
  const [categoryName, setCategoryName] = useState("");
  const [selectedVolunteer, setSelectedVolunteer] = useState({});
  const [activeTab, setActiveTab] = useState("overview");
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [msgType, setMsgType] = useState("error");

  const showMsg = (text, type = "error") => {
    setMessage(text);
    setMsgType(type);
    setTimeout(() => setMessage(""), 5000);
  };

  const availableVolunteers = useMemo(
    () => volunteers.filter((v) => v.status === "Active" && v.volunteer_profile?.is_available),
    [volunteers]
  );

  const loadData = useCallback(async () => {
    setLoading(true);
    setMessage("");
    try {
      const [pending, volunteersRes, approved, analyticsRes, categoriesRes, usersRes] =
        await Promise.all([
          api.get("/admin/pending-verifications"),
          api.get("/admin/volunteers"),
          api.get("/admin/approved-requests"),
          api.get("/admin/analytics"),
          api.get("/categories"),
          api.get("/admin/users"),
        ]);

      setPendingUsers(pending.data);
      setVolunteers(volunteersRes.data);
      setApprovedRequests(approved.data);
      setAnalytics(analyticsRes.data);
      setCategories(categoriesRes.data);
      setAllUsers(usersRes.data);
    } catch (err) {
      showMsg(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, []);

  const loadAuditLogs = useCallback(async () => {
    try {
      const { data } = await api.get("/admin/audit-logs?limit=100");
      setAuditLogs(data);
    } catch (err) {
      showMsg(extractApiError(err));
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  useEffect(() => {
    if (activeTab === "audit") {
      loadAuditLogs();
    }
  }, [activeTab, loadAuditLogs]);

  const verifyUser = async (userId, approve) => {
    try {
      await api.post(`/admin/verify/${userId}`, { approve });
      showMsg(`User ${approve ? "approved" : "rejected"} successfully.`, "success");
      loadData();
    } catch (err) {
      showMsg(extractApiError(err));
    }
  };

  const updateUserStatus = async (userId, newStatus) => {
    try {
      await api.patch(`/admin/users/${userId}/status`, { status: newStatus });
      showMsg(`User status updated to ${newStatus}.`, "success");
      loadData();
    } catch (err) {
      showMsg(extractApiError(err));
    }
  };

  const addCategory = async (event) => {
    event.preventDefault();
    try {
      await api.post("/categories", { category_name: categoryName });
      setCategoryName("");
      showMsg("Category created.", "success");
      loadData();
    } catch (err) {
      showMsg(extractApiError(err));
    }
  };

  const toggleCategory = async (categoryId) => {
    try {
      await api.patch(`/categories/${categoryId}/toggle`);
      loadData();
    } catch (err) {
      showMsg(extractApiError(err));
    }
  };

  const createAssignment = async (requestId) => {
    const volunteerId = selectedVolunteer[requestId];
    if (!volunteerId) {
      showMsg("Select a volunteer before assigning.");
      return;
    }
    try {
      await api.post("/admin/assignments", {
        request_id: Number(requestId),
        volunteer_id: Number(volunteerId),
      });
      showMsg("Assignment created successfully.", "success");
      loadData();
    } catch (err) {
      showMsg(extractApiError(err));
    }
  };

  const sweepExpired = async () => {
    try {
      const { data } = await api.post("/admin/sweep-expired");
      showMsg(`Expired sweep done. ${data.updated} listing(s) marked expired.`, "success");
      loadData();
    } catch (err) {
      showMsg(extractApiError(err));
    }
  };

  const TABS = [
    { key: "overview", label: "Overview" },
    { key: "verifications", label: `Verifications${pendingUsers.length ? ` (${pendingUsers.length})` : ""}` },
    { key: "assignments", label: `Assignments${approvedRequests.length ? ` (${approvedRequests.length})` : ""}` },
    { key: "categories", label: "Categories" },
    { key: "users", label: "Users" },
    { key: "audit", label: "Audit Logs" },
  ];

  return (
    <div className="dashboard-stack">
      {/* Header */}
      <section className="glass panel">
        <div className="panel-header">
          <h2>Admin Control Center</h2>
          <div className="row-actions">
            <button className="btn ghost" onClick={sweepExpired}>
              Sweep Expired
            </button>
            <button className="btn" onClick={loadData} disabled={loading}>
              {loading ? "Loading..." : "Refresh"}
            </button>
          </div>
        </div>
        {message && (
          <p className={msgType === "success" ? "success-text" : "error-text"}>{message}</p>
        )}
      </section>

      {/* Tab Navigation */}
      <div className="tabs" style={{ flexWrap: "wrap" }}>
        {TABS.map((tab) => (
          <button
            key={tab.key}
            className={`tab ${activeTab === tab.key ? "active" : ""}`}
            onClick={() => setActiveTab(tab.key)}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* OVERVIEW TAB */}
      {activeTab === "overview" && analytics && (
        <>
          <section className="metrics-grid">
            <article className="metric-card glass">
              <h4>Total Users</h4>
              <p>{analytics.users_total}</p>
            </article>
            <article className="metric-card glass">
              <h4>Verified Donors</h4>
              <p style={{ color: "var(--accent)" }}>{analytics.donors_verified}</p>
            </article>
            <article className="metric-card glass">
              <h4>Verified Receivers</h4>
              <p style={{ color: "var(--accent)" }}>{analytics.receivers_verified}</p>
            </article>
            <article className="metric-card glass">
              <h4>Volunteers</h4>
              <p>{analytics.volunteers_total}</p>
            </article>
            <article className="metric-card glass">
              <h4>Total Listings</h4>
              <p>{analytics.listings_total}</p>
            </article>
            <article className="metric-card glass">
              <h4>Open Listings</h4>
              <p style={{ color: "var(--accent-2)" }}>{analytics.listings_open}</p>
            </article>
            <article className="metric-card glass">
              <h4>Allocated</h4>
              <p style={{ color: "var(--accent-2)" }}>{analytics.listings_allocated}</p>
            </article>
            <article className="metric-card glass">
              <h4>Picked Up</h4>
              <p>{analytics.listings_picked}</p>
            </article>
            <article className="metric-card glass">
              <h4>Total Requests</h4>
              <p>{analytics.requests_total}</p>
            </article>
            <article className="metric-card glass">
              <h4>Pending Requests</h4>
              <p style={{ color: "var(--accent-2)" }}>{analytics.requests_pending}</p>
            </article>
            <article className="metric-card glass">
              <h4>Approved Requests</h4>
              <p style={{ color: "var(--accent)" }}>{analytics.requests_approved}</p>
            </article>
            <article className="metric-card glass">
              <h4>Delivered Trips</h4>
              <p style={{ color: "var(--accent)" }}>{analytics.deliveries_delivered}</p>
            </article>
            <article className="metric-card glass">
              <h4>Failed Deliveries</h4>
              <p style={{ color: "var(--danger)" }}>{analytics.deliveries_failed}</p>
            </article>
            <article className="metric-card glass">
              <h4>Qty Rescued</h4>
              <p style={{ color: "var(--accent)" }}>{analytics.total_qty_rescued}</p>
            </article>
          </section>
        </>
      )}

      {/* VERIFICATIONS TAB */}
      {activeTab === "verifications" && (
        <section className="glass panel">
          <h3>Pending Verifications</h3>
          {!pendingUsers.length ? (
            <p className="muted">No pending verifications.</p>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Name</th>
                    <th>Email</th>
                    <th>Phone</th>
                    <th>Role</th>
                    <th>Registered</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {pendingUsers.map((user) => (
                    <tr key={user.user_id}>
                      <td>{user.user_id}</td>
                      <td>{user.full_name}</td>
                      <td>{user.email}</td>
                      <td>{user.phone}</td>
                      <td>
                        <span className="badge">{user.role.role_name}</span>
                      </td>
                      <td>{new Date(user.created_at).toLocaleDateString()}</td>
                      <td className="row-actions">
                        <button
                          className="btn tiny"
                          onClick={() => verifyUser(user.user_id, true)}
                        >
                          Approve
                        </button>
                        <button
                          className="btn tiny danger"
                          onClick={() => verifyUser(user.user_id, false)}
                        >
                          Reject
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {/* ASSIGNMENTS TAB */}
      {activeTab === "assignments" && (
        <section className="glass panel">
          <h3>Approved Requests Awaiting Volunteer Assignment</h3>
          {!approvedRequests.length ? (
            <p className="muted">No approved requests waiting for assignment.</p>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Request ID</th>
                    <th>Listing ID</th>
                    <th>Receiver ID</th>
                    <th>Qty</th>
                    <th>Requested At</th>
                    <th>Assign Volunteer</th>
                  </tr>
                </thead>
                <tbody>
                  {approvedRequests.map((request) => (
                    <tr key={request.request_id}>
                      <td>{request.request_id}</td>
                      <td>{request.listing_id}</td>
                      <td>{request.receiver_id}</td>
                      <td>{request.requested_qty}</td>
                      <td>{new Date(request.requested_at).toLocaleString()}</td>
                      <td className="row-actions">
                        <select
                          value={selectedVolunteer[request.request_id] || ""}
                          onChange={(event) =>
                            setSelectedVolunteer((prev) => ({
                              ...prev,
                              [request.request_id]: event.target.value,
                            }))
                          }
                        >
                          <option value="">
                            {availableVolunteers.length
                              ? "Select volunteer"
                              : "No volunteers available"}
                          </option>
                          {availableVolunteers.map((v) => (
                            <option key={v.user_id} value={v.user_id}>
                              {v.full_name} ({v.volunteer_profile?.vehicle_type})
                            </option>
                          ))}
                        </select>
                        <button
                          className="btn tiny"
                          onClick={() => createAssignment(request.request_id)}
                          disabled={!selectedVolunteer[request.request_id]}
                        >
                          Assign
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {/* CATEGORIES TAB */}
      {activeTab === "categories" && (
        <section className="glass panel">
          <h3>Category Management</h3>
          <form className="inline-form" onSubmit={addCategory} style={{ marginBottom: "0.75rem" }}>
            <input
              placeholder="New category name"
              value={categoryName}
              onChange={(event) => setCategoryName(event.target.value)}
              required
            />
            <button className="btn" type="submit">
              Add Category
            </button>
          </form>
          <p className="muted" style={{ fontSize: "0.85rem", marginBottom: "0.5rem" }}>
            Click a category chip to toggle active/inactive status.
          </p>
          <div className="category-grid">
            {categories.map((cat) => (
              <button
                key={cat.category_id}
                className={`chip ${cat.is_active ? "active" : "inactive"}`}
                onClick={() => toggleCategory(cat.category_id)}
                title={cat.is_active ? "Click to deactivate" : "Click to activate"}
              >
                {cat.category_name} {cat.is_active ? "" : "(inactive)"}
              </button>
            ))}
          </div>
        </section>
      )}

      {/* USERS TAB */}
      {activeTab === "users" && (
        <section className="glass panel">
          <h3>All Users</h3>
          <p className="muted" style={{ fontSize: "0.84rem", marginBottom: "0.5rem" }}>
            {allUsers.length} user(s) registered on the platform.
          </p>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Phone</th>
                  <th>Role</th>
                  <th>Status</th>
                  <th>Joined</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {allUsers.map((user) => (
                  <tr key={user.user_id}>
                    <td>{user.user_id}</td>
                    <td>{user.full_name}</td>
                    <td>{user.email}</td>
                    <td>{user.phone}</td>
                    <td>
                      <span className="badge">{user.role.role_name}</span>
                    </td>
                    <td>
                      <span
                        style={{
                          color:
                            user.status === "Active"
                              ? "var(--accent)"
                              : user.status === "Inactive"
                              ? "var(--danger)"
                              : "var(--accent-2)",
                          fontWeight: 600,
                          fontSize: "0.84rem",
                        }}
                      >
                        {user.status}
                      </span>
                    </td>
                    <td>{new Date(user.created_at).toLocaleDateString()}</td>
                    <td className="row-actions">
                      {user.role.role_name !== "admin" && (
                        <>
                          {user.status !== "Active" && (
                            <button
                              className="btn tiny"
                              onClick={() => updateUserStatus(user.user_id, "Active")}
                            >
                              Activate
                            </button>
                          )}
                          {user.status === "Active" && (
                            <button
                              className="btn tiny danger"
                              onClick={() => updateUserStatus(user.user_id, "Inactive")}
                            >
                              Deactivate
                            </button>
                          )}
                        </>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {/* AUDIT LOGS TAB */}
      {activeTab === "audit" && (
        <section className="glass panel">
          <div className="panel-header">
            <h3>Audit Logs (last 100)</h3>
            <button className="btn ghost" onClick={loadAuditLogs}>
              Refresh Logs
            </button>
          </div>
          {!auditLogs.length ? (
            <p className="muted">No audit logs found.</p>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Log ID</th>
                    <th>Actor ID</th>
                    <th>Action</th>
                    <th>Entity</th>
                    <th>Entity ID</th>
                    <th>Timestamp</th>
                  </tr>
                </thead>
                <tbody>
                  {auditLogs.map((log) => (
                    <tr key={log.log_id}>
                      <td>{log.log_id}</td>
                      <td>{log.actor_user_id}</td>
                      <td>{log.action}</td>
                      <td>{log.entity_name}</td>
                      <td>{log.entity_id ?? "—"}</td>
                      <td>{new Date(log.created_at).toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}
    </div>
  );
}

