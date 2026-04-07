import { useCallback, useEffect, useState } from "react";

import api, { extractApiError } from "../api/client";

export default function ReceiverDashboard({ user }) {
  const [listings, setListings] = useState([]);
  const [categories, setCategories] = useState([]);
  const [myRequests, setMyRequests] = useState([]);
  const [requestedQty, setRequestedQty] = useState({});
  const [feedbackData, setFeedbackData] = useState({});
  const [receiptComments, setReceiptComments] = useState({});
  const [searchText, setSearchText] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("");
  const [message, setMessage] = useState("");
  const [msgType, setMsgType] = useState("error");
  const [loading, setLoading] = useState(false);

  const showMsg = (text, type = "error") => {
    setMessage(text);
    setMsgType(type);
    setTimeout(() => setMessage(""), 5000);
  };

  const loadData = useCallback(async () => {
    setLoading(true);
    setMessage("");
    try {
      const params = {};
      if (searchText) params.q = searchText;
      if (selectedCategory) params.category_id = selectedCategory;

      const [listingsRes, requestsRes, categoriesRes] = await Promise.all([
        api.get("/listings/open", { params }),
        api.get("/requests/mine"),
        api.get("/categories"),
      ]);
      setListings(listingsRes.data);
      setMyRequests(requestsRes.data);
      setCategories(categoriesRes.data.filter((c) => c.is_active));
    } catch (err) {
      showMsg(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, [searchText, selectedCategory]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const requestPickup = async (listingId, listingQty) => {
    const qty = Number(requestedQty[listingId] || 1);
    if (qty <= 0 || qty > listingQty) {
      showMsg("Requested quantity must be between 1 and listing quantity.");
      return;
    }
    try {
      await api.post("/requests", { listing_id: listingId, requested_qty: qty });
      showMsg("Pickup request submitted.", "success");
      loadData();
    } catch (err) {
      showMsg(extractApiError(err));
    }
  };

  const cancelRequest = async (requestId) => {
    try {
      await api.patch(`/requests/${requestId}/cancel`);
      showMsg("Request cancelled.", "success");
      loadData();
    } catch (err) {
      showMsg(extractApiError(err));
    }
  };

  const confirmReceipt = async (requestId) => {
    try {
      await api.post(`/requests/${requestId}/confirm-receipt`, {
        comments: receiptComments[requestId] || null,
      });
      showMsg("Receipt confirmed successfully.", "success");
      loadData();
    } catch (err) {
      showMsg(extractApiError(err));
    }
  };

  const submitFeedback = async (requestId) => {
    const form = feedbackData[requestId] || {};
    const rating = Number(form.rating || 0);
    if (rating < 1 || rating > 5) {
      showMsg("Rating must be between 1 and 5.");
      return;
    }
    try {
      await api.post(`/requests/${requestId}/feedback`, {
        rating,
        comments: form.comments || null,
      });
      showMsg("Feedback submitted.", "success");
      loadData();
    } catch (err) {
      showMsg(extractApiError(err));
    }
  };

  const alreadyRequested = (listingId) =>
    myRequests.some(
      (r) =>
        r.listing_id === listingId &&
        (r.request_status === "Pending" || r.request_status === "Approved")
    );

  return (
    <div className="dashboard-stack">
      <section className="glass panel">
        <div className="panel-header">
          <h2>Receiver Dashboard</h2>
          <div className="row-actions">
            <button className="btn" onClick={loadData} disabled={loading}>
              {loading ? "Loading..." : "Refresh"}
            </button>
          </div>
        </div>
        {message && (
          <p className={msgType === "success" ? "success-text" : "error-text"}>{message}</p>
        )}
      </section>

      <section className="glass panel">
        <h3>Browse Available Food</h3>
        <div className="panel-actions" style={{ marginBottom: "0.75rem" }}>
          <input
            placeholder="Search by title..."
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            style={{ flex: 1 }}
          />
          <select
            value={selectedCategory}
            onChange={(e) => setSelectedCategory(e.target.value)}
          >
            <option value="">All Categories</option>
            {categories.map((cat) => (
              <option key={cat.category_id} value={cat.category_id}>
                {cat.category_name}
              </option>
            ))}
          </select>
          <button className="btn" onClick={loadData} disabled={loading}>
            Search
          </button>
          {(searchText || selectedCategory) && (
            <button
              className="btn ghost"
              onClick={() => {
                setSearchText("");
                setSelectedCategory("");
              }}
            >
              Clear
            </button>
          )}
        </div>

        {!listings.length ? (
          <p className="muted">No open listings match your search right now.</p>
        ) : (
          <div className="listing-grid">
            {listings.map((listing) => {
              const hasActiveRequest = alreadyRequested(listing.listing_id);
              return (
                <article key={listing.listing_id} className="listing-card">
                  <h4>{listing.food_title}</h4>
                  {listing.category_name && (
                    <p style={{ fontSize: "0.82rem", color: "var(--accent)", fontWeight: 600 }}>
                      {listing.category_name}
                    </p>
                  )}
                  {listing.donor_name && (
                    <p className="muted" style={{ fontSize: "0.82rem" }}>
                      Donated by: <strong>{listing.donor_name}</strong>
                    </p>
                  )}
                  <p className="muted" style={{ fontSize: "0.84rem" }}>
                    Qty: <strong>{listing.quantity} {listing.quantity_unit}</strong>
                  </p>
                  {listing.donor_address && (
                    <p className="muted" style={{ fontSize: "0.82rem" }}>
                      Pickup: {listing.donor_address}
                    </p>
                  )}
                  <p className="muted" style={{ fontSize: "0.82rem" }}>
                    Pickup window:
                    <br />
                    {new Date(listing.pickup_window_start).toLocaleString()} –{" "}
                    {new Date(listing.pickup_window_end).toLocaleString()}
                  </p>
                  <p className="muted" style={{ fontSize: "0.82rem" }}>
                    Expires: {new Date(listing.expiry_time).toLocaleString()}
                  </p>
                  {hasActiveRequest ? (
                    <p className="success-text" style={{ fontSize: "0.84rem" }}>
                      ✓ Already requested
                    </p>
                  ) : (
                    <div className="inline-form">
                      <input
                        type="number"
                        min="1"
                        max={listing.quantity}
                        value={requestedQty[listing.listing_id] || 1}
                        onChange={(event) =>
                          setRequestedQty((prev) => ({
                            ...prev,
                            [listing.listing_id]: event.target.value,
                          }))
                        }
                        style={{ width: "5rem" }}
                      />
                      <button
                        className="btn tiny"
                        onClick={() => requestPickup(listing.listing_id, listing.quantity)}
                      >
                        Request
                      </button>
                    </div>
                  )}
                </article>
              );
            })}
          </div>
        )}
      </section>

      <section className="glass panel">
        <h3>My Requests</h3>
        {!myRequests.length ? (
          <p className="muted">You have not made any requests yet.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Request #</th>
                  <th>Listing #</th>
                  <th>Qty</th>
                  <th>Status</th>
                  <th>Requested At</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {myRequests.map((request) => (
                  <tr key={request.request_id}>
                    <td>{request.request_id}</td>
                    <td>{request.listing_id}</td>
                    <td>{request.requested_qty}</td>
                    <td>
                      <span
                        style={{
                          color:
                            request.request_status === "Approved"
                              ? "var(--accent)"
                              : request.request_status === "Rejected" ||
                                request.request_status === "Cancelled"
                              ? "var(--danger)"
                              : "inherit",
                          fontWeight: 600,
                          fontSize: "0.84rem",
                        }}
                      >
                        {request.request_status}
                      </span>
                    </td>
                    <td style={{ fontSize: "0.82rem" }}>
                      {new Date(request.requested_at).toLocaleString()}
                    </td>
                    <td>
                      <div className="stacked-actions">
                        {request.request_status === "Pending" && (
                          <button
                            className="btn tiny danger"
                            onClick={() => cancelRequest(request.request_id)}
                          >
                            Cancel
                          </button>
                        )}

                        {request.request_status === "Approved" &&
                          request.delivery_status === "Delivered" && (
                          <div className="inline-form">
                            <input
                              placeholder="Optional receipt note"
                              value={receiptComments[request.request_id] || ""}
                              onChange={(event) =>
                                setReceiptComments((prev) => ({
                                  ...prev,
                                  [request.request_id]: event.target.value,
                                }))
                              }
                            />
                            <button
                              className="btn tiny"
                              onClick={() => confirmReceipt(request.request_id)}
                            >
                              Confirm Receipt
                            </button>
                          </div>
                        )}

                        {request.request_status === "Completed" && (
                          <div className="stacked-actions">
                            <p className="success-text" style={{ fontSize: "0.84rem", margin: 0 }}>
                              ✓ Receipt confirmed
                            </p>
                            <div className="inline-form">
                              <input
                                type="number"
                                placeholder="Rating 1–5"
                                min="1"
                                max="5"
                                style={{ width: "6rem" }}
                                value={feedbackData[request.request_id]?.rating || ""}
                                onChange={(event) =>
                                  setFeedbackData((prev) => ({
                                    ...prev,
                                    [request.request_id]: {
                                      ...prev[request.request_id],
                                      rating: event.target.value,
                                    },
                                  }))
                                }
                              />
                              <input
                                placeholder="Feedback comments"
                                value={feedbackData[request.request_id]?.comments || ""}
                                onChange={(event) =>
                                  setFeedbackData((prev) => ({
                                    ...prev,
                                    [request.request_id]: {
                                      ...prev[request.request_id],
                                      comments: event.target.value,
                                    },
                                  }))
                                }
                              />
                              <button
                                className="btn tiny"
                                onClick={() => submitFeedback(request.request_id)}
                              >
                                Feedback
                              </button>
                            </div>
                          </div>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );

}
