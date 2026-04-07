import { useCallback, useEffect, useState } from "react";

import api, { extractApiError } from "../api/client";

export default function VolunteerDashboard({ user }) {
  const [assignments, setAssignments] = useState([]);
  const [deliveryMap, setDeliveryMap] = useState({});
  const [proofMap, setProofMap] = useState({});
  const [availability, setAvailability] = useState(
    user?.volunteer_profile?.is_available ?? true
  );
  const [message, setMessage] = useState("");
  const [msgType, setMsgType] = useState("error");
  const [loading, setLoading] = useState(false);

  const showMsg = (text, type = "error") => {
    setMessage(text);
    setMsgType(type);
  };

  const loadData = useCallback(async () => {
    setLoading(true);
    setMessage("");
    try {
      const { data } = await api.get("/assignments/mine");
      setAssignments(data);

      const deliveryResults = await Promise.all(
        data.map((item) =>
          api
            .get(`/assignments/${item.assignment_id}/delivery`)
            .then((res) => [item.assignment_id, res.data])
            .catch(() => [item.assignment_id, null])
        )
      );

      setDeliveryMap(Object.fromEntries(deliveryResults));
    } catch (err) {
      showMsg(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const updateStatus = async (assignmentId, assignmentStatus) => {
    try {
      await api.patch(`/assignments/${assignmentId}/status`, {
        assignment_status: assignmentStatus,
        proof_image_url: proofMap[assignmentId] || null,
      });
      showMsg(`Assignment #${assignmentId} marked ${assignmentStatus}.`, "success");
      loadData();
    } catch (err) {
      showMsg(extractApiError(err));
    }
  };

  const updateAvailability = async () => {
    try {
      const next = !availability;
      await api.patch(`/assignments/availability/${next}`);
      setAvailability(next);
      showMsg(`Availability updated: ${next ? "Available" : "Unavailable"}.`, "success");
    } catch (err) {
      showMsg(extractApiError(err));
    }
  };

  const activeCount = assignments.filter(
    (a) => a.assignment_status === "Assigned" || a.assignment_status === "Picked"
  ).length;
  const deliveredCount = assignments.filter((a) => a.assignment_status === "Delivered").length;
  const failedCount = assignments.filter((a) => a.assignment_status === "Failed").length;

  return (
    <div className="dashboard-stack">
      <section className="glass panel">
        <div className="panel-header">
          <h2>Volunteer Dashboard</h2>
          <div className="row-actions">
            <button className="btn" onClick={loadData} disabled={loading}>
              {loading ? "Loading..." : "Refresh"}
            </button>
            <button
              className={`btn ${availability ? "ghost" : ""}`}
              onClick={updateAvailability}
            >
              {availability ? "Go Unavailable" : "Go Available"}
            </button>
          </div>
        </div>
        {message && (
          <p className={msgType === "success" ? "success-text" : "error-text"}>{message}</p>
        )}
      </section>

      <section className="metrics-grid">
        <article className="metric-card glass">
          <h4>Status</h4>
          <p style={{ color: availability ? "var(--accent)" : "var(--danger)", fontSize: "1rem" }}>
            {availability ? "Available" : "Unavailable"}
          </p>
        </article>
        <article className="metric-card glass">
          <h4>Active Jobs</h4>
          <p>{activeCount}</p>
        </article>
        <article className="metric-card glass">
          <h4>Delivered</h4>
          <p style={{ color: "var(--accent)" }}>{deliveredCount}</p>
        </article>
        <article className="metric-card glass">
          <h4>Failed</h4>
          <p style={{ color: "var(--danger)" }}>{failedCount}</p>
        </article>
      </section>

      <section className="glass panel">
        <h3>My Assignments</h3>
        {!assignments.length ? (
          <p className="muted">No assignments yet. Ensure you are marked as available so admin can assign pickups.</p>
        ) : (
          <div className="dashboard-stack">
            {assignments.map((assignment) => {
              const delivery = deliveryMap[assignment.assignment_id];
              const isActive =
                assignment.assignment_status === "Assigned" ||
                assignment.assignment_status === "Picked";
              const borderColor =
                assignment.assignment_status === "Delivered"
                  ? "var(--accent)"
                  : assignment.assignment_status === "Failed"
                  ? "var(--danger)"
                  : "var(--accent-2)";
              return (
                <article
                  key={assignment.assignment_id}
                  className="glass panel"
                  style={{ borderLeft: `4px solid ${borderColor}` }}
                >
                  <div className="panel-header">
                    <div className="row-actions">
                      <strong>Assignment #{assignment.assignment_id}</strong>
                      <span className="badge">{assignment.assignment_status}</span>
                    </div>
                    <span className="muted" style={{ fontSize: "0.82rem" }}>
                      Request #{assignment.request_id} &nbsp;|&nbsp;
                      Assigned: {new Date(assignment.assigned_at).toLocaleString()}
                    </span>
                  </div>

                  {assignment.food_title && (
                    <p style={{ margin: "0.5rem 0 0.25rem", fontWeight: 600, fontSize: "1rem" }}>
                      {assignment.food_title}
                      {assignment.quantity != null && (
                        <span className="muted" style={{ fontWeight: 400, marginLeft: "0.5rem", fontSize: "0.88rem" }}>
                          ({assignment.quantity} {assignment.quantity_unit})
                        </span>
                      )}
                    </p>
                  )}

                  <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.75rem", marginTop: "0.5rem" }}>
                    <div className="glass" style={{ padding: "0.6rem 0.75rem", borderRadius: "0.5rem", borderLeft: "3px solid var(--accent)" }}>
                      <p style={{ fontWeight: 600, fontSize: "0.85rem", marginBottom: "0.25rem" }}>📦 Pickup (Donor)</p>
                      <p style={{ fontSize: "0.84rem" }}>{assignment.donor_name || "—"}</p>
                      <p className="muted" style={{ fontSize: "0.82rem" }}>{assignment.donor_address || "No address"}</p>
                      {assignment.donor_phone && (
                        <p className="muted" style={{ fontSize: "0.82rem" }}>Tel: {assignment.donor_phone}</p>
                      )}
                    </div>
                    <div className="glass" style={{ padding: "0.6rem 0.75rem", borderRadius: "0.5rem", borderLeft: "3px solid var(--accent-2)" }}>
                      <p style={{ fontWeight: 600, fontSize: "0.85rem", marginBottom: "0.25rem" }}>📍 Deliver (Receiver)</p>
                      <p style={{ fontSize: "0.84rem" }}>{assignment.receiver_name || "—"}</p>
                      <p className="muted" style={{ fontSize: "0.82rem" }}>{assignment.receiver_address || "No address"}</p>
                      {assignment.receiver_phone && (
                        <p className="muted" style={{ fontSize: "0.82rem" }}>Tel: {assignment.receiver_phone}</p>
                      )}
                    </div>
                  </div>

                  {delivery && (
                    <div style={{ marginTop: "0.5rem", fontSize: "0.9rem", display: "flex", gap: "1rem", flexWrap: "wrap" }}>
                      <span className="muted">
                        Delivery: <strong>{delivery.delivery_status}</strong>
                      </span>
                      {delivery.pickup_time && (
                        <span className="muted">
                          Picked: <strong>{new Date(delivery.pickup_time).toLocaleString()}</strong>
                        </span>
                      )}
                      {delivery.drop_time && (
                        <span className="muted">
                          Dropped: <strong>{new Date(delivery.drop_time).toLocaleString()}</strong>
                        </span>
                      )}
                      {delivery.proof_image_url && (
                        <span className="muted">
                          Proof:{" "}
                          <a href={delivery.proof_image_url} target="_blank" rel="noreferrer">
                            View
                          </a>
                        </span>
                      )}
                    </div>
                  )}

                  {isActive && (
                    <div className="stacked-actions" style={{ marginTop: "0.75rem" }}>
                      <label style={{ fontSize: "0.86rem" }}>
                        Proof image URL (optional)
                        <input
                          placeholder="https://..."
                          value={proofMap[assignment.assignment_id] || ""}
                          onChange={(event) =>
                            setProofMap((prev) => ({
                              ...prev,
                              [assignment.assignment_id]: event.target.value,
                            }))
                          }
                        />
                      </label>
                      <div className="row-actions">
                        {assignment.assignment_status === "Assigned" && (
                          <>
                            <button
                              className="btn tiny"
                              onClick={() => updateStatus(assignment.assignment_id, "Picked")}
                            >
                              Mark Picked Up
                            </button>
                            <button
                              className="btn tiny danger"
                              onClick={() => updateStatus(assignment.assignment_id, "Failed")}
                            >
                              Mark Failed
                            </button>
                          </>
                        )}
                        {assignment.assignment_status === "Picked" && (
                          <>
                            <button
                              className="btn tiny"
                              onClick={() => updateStatus(assignment.assignment_id, "Delivered")}
                            >
                              Mark Delivered
                            </button>
                            <button
                              className="btn tiny danger"
                              onClick={() => updateStatus(assignment.assignment_id, "Failed")}
                            >
                              Mark Failed
                            </button>
                          </>
                        )}
                      </div>
                    </div>
                  )}
                </article>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}


