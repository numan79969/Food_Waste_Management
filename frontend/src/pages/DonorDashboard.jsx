import { useCallback, useEffect, useState } from "react";

import api, { extractApiError } from "../api/client";

const initialListing = {
  category_id: "",
  food_title: "",
  quantity: 1,
  quantity_unit: "Meals",
  prepared_time: "",
  expiry_time: "",
  pickup_window_start: "",
  pickup_window_end: "",
};

export default function DonorDashboard() {
  const [categories, setCategories] = useState([]);
  const [listings, setListings] = useState([]);
  const [requestsMap, setRequestsMap] = useState({});
  const [listingForm, setListingForm] = useState(initialListing);
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setMessage("");
    try {
      const [categoriesRes, listingsRes] = await Promise.all([
        api.get("/categories"),
        api.get("/listings/mine"),
      ]);
      setCategories(categoriesRes.data.filter((item) => item.is_active));
      setListings(listingsRes.data);
    } catch (err) {
      setMessage(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const loadRequests = async (listingId) => {
    try {
      const { data } = await api.get(`/listings/${listingId}/requests`);
      setRequestsMap((prev) => ({ ...prev, [listingId]: data }));
    } catch (err) {
      setMessage(extractApiError(err));
    }
  };

  const createListing = async (event) => {
    event.preventDefault();
    try {
      await api.post("/listings", {
        ...listingForm,
        category_id: Number(listingForm.category_id),
        quantity: Number(listingForm.quantity),
        prepared_time: listingForm.prepared_time
          ? new Date(listingForm.prepared_time).toISOString()
          : null,
        expiry_time: new Date(listingForm.expiry_time).toISOString(),
        pickup_window_start: new Date(listingForm.pickup_window_start).toISOString(),
        pickup_window_end: new Date(listingForm.pickup_window_end).toISOString(),
      });
      setListingForm(initialListing);
      setMessage("Listing created successfully.");
      loadData();
    } catch (err) {
      setMessage(extractApiError(err));
    }
  };

  const decideRequest = async (listingId, requestId, decision) => {
    try {
      await api.post(`/listings/${listingId}/requests/${requestId}/decision`, { decision });
      setMessage(`Request ${decision.toLowerCase()} successfully.`);
      loadRequests(listingId);
      loadData();
    } catch (err) {
      setMessage(extractApiError(err));
    }
  };

  const cancelListing = async (listingId) => {
    try {
      await api.patch(`/listings/${listingId}/cancel`);
      setMessage("Listing cancelled.");
      loadData();
    } catch (err) {
      setMessage(extractApiError(err));
    }
  };

  return (
    <div className="dashboard-stack">
      <section className="glass panel">
        <div className="panel-header">
          <h2>Donor Dashboard</h2>
          <button className="btn" onClick={loadData} disabled={loading}>
            Refresh
          </button>
        </div>
        {message && <p className="error-text">{message}</p>}
      </section>

      <section className="glass panel">
        <h3>Create Food Listing</h3>
        <form className="grid-form two-col" onSubmit={createListing}>
          <label>
            Title
            <input
              value={listingForm.food_title}
              onChange={(event) =>
                setListingForm((prev) => ({ ...prev, food_title: event.target.value }))
              }
              required
            />
          </label>

          <label>
            Category
            <select
              value={listingForm.category_id}
              onChange={(event) =>
                setListingForm((prev) => ({ ...prev, category_id: event.target.value }))
              }
              required
            >
              <option value="">Select category</option>
              {categories.map((cat) => (
                <option key={cat.category_id} value={cat.category_id}>
                  {cat.category_name}
                </option>
              ))}
            </select>
          </label>

          <label>
            Quantity
            <input
              type="number"
              min="1"
              value={listingForm.quantity}
              onChange={(event) =>
                setListingForm((prev) => ({ ...prev, quantity: event.target.value }))
              }
              required
            />
          </label>

          <label>
            Quantity Unit
            <select
              value={listingForm.quantity_unit}
              onChange={(event) =>
                setListingForm((prev) => ({ ...prev, quantity_unit: event.target.value }))
              }
            >
              <option>Packets</option>
              <option>Kg</option>
              <option>Meals</option>
            </select>
          </label>

          <label>
            Prepared Time
            <input
              type="datetime-local"
              value={listingForm.prepared_time}
              onChange={(event) =>
                setListingForm((prev) => ({ ...prev, prepared_time: event.target.value }))
              }
            />
          </label>

          <label>
            Expiry Time
            <input
              type="datetime-local"
              value={listingForm.expiry_time}
              onChange={(event) =>
                setListingForm((prev) => ({ ...prev, expiry_time: event.target.value }))
              }
              required
            />
          </label>

          <label>
            Pickup Window Start
            <input
              type="datetime-local"
              value={listingForm.pickup_window_start}
              onChange={(event) =>
                setListingForm((prev) => ({ ...prev, pickup_window_start: event.target.value }))
              }
              required
            />
          </label>

          <label>
            Pickup Window End
            <input
              type="datetime-local"
              value={listingForm.pickup_window_end}
              onChange={(event) =>
                setListingForm((prev) => ({ ...prev, pickup_window_end: event.target.value }))
              }
              required
            />
          </label>

          <button className="btn" type="submit">
            Publish Listing
          </button>
        </form>
      </section>

      <section className="glass panel">
        <h3>My Listings</h3>
        {!listings.length ? (
          <p className="muted">No listings created yet.</p>
        ) : (
          <div className="listing-grid">
            {listings.map((listing) => (
              <article key={listing.listing_id} className="listing-card">
                <div>
                  <h4>{listing.food_title}</h4>
                  <p className="muted">
                    Qty: {listing.quantity} {listing.quantity_unit}
                  </p>
                  <p className="muted">Status: {listing.listing_status}</p>
                </div>
                <div className="row-actions">
                  <button className="btn tiny" onClick={() => loadRequests(listing.listing_id)}>
                    View Requests
                  </button>
                  {listing.listing_status === "Open" && (
                    <button className="btn tiny danger" onClick={() => cancelListing(listing.listing_id)}>
                      Cancel Listing
                    </button>
                  )}
                </div>

                {requestsMap[listing.listing_id]?.length > 0 && (
                  <div className="table-wrap nested">
                    <table>
                      <thead>
                        <tr>
                          <th>Request ID</th>
                          <th>Receiver</th>
                          <th>Qty</th>
                          <th>Status</th>
                          <th>Action</th>
                        </tr>
                      </thead>
                      <tbody>
                        {requestsMap[listing.listing_id].map((request) => (
                          <tr key={request.request_id}>
                            <td>{request.request_id}</td>
                            <td>{request.receiver_id}</td>
                            <td>{request.requested_qty}</td>
                            <td>{request.request_status}</td>
                            <td className="row-actions">
                              {request.request_status === "Pending" && (
                                <>
                                  <button
                                    className="btn tiny"
                                    onClick={() =>
                                      decideRequest(listing.listing_id, request.request_id, "Approved")
                                    }
                                  >
                                    Approve
                                  </button>
                                  <button
                                    className="btn tiny danger"
                                    onClick={() =>
                                      decideRequest(listing.listing_id, request.request_id, "Rejected")
                                    }
                                  >
                                    Reject
                                  </button>
                                </>
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
