import { useState } from "react";
import { useNavigate } from "react-router-dom";

const initialRegister = {
  full_name: "",
  email: "",
  phone: "",
  password: "",
  role_name: "donor",
  organization_name: "",
  donor_type: "Restaurant",
  address: "",
  registration_no: "",
  capacity_people: "",
  vehicle_type: "Bike",
  license_no: "",
  service_area: "",
};

export default function AuthPage({ onLogin, onRegister }) {
  const navigate = useNavigate();
  const [mode, setMode] = useState("login");
  const [loginForm, setLoginForm] = useState({ email: "", password: "" });
  const [registerForm, setRegisterForm] = useState(initialRegister);
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  const handleLoginSubmit = async (event) => {
    event.preventDefault();
    setLoading(true);
    setMessage("");
    const result = await onLogin(loginForm);
    if (result.ok) {
      navigate("/dashboard");
    } else {
      setMessage(result.message || "Login failed");
    }
    setLoading(false);
  };

  const handleRegisterSubmit = async (event) => {
    event.preventDefault();
    setLoading(true);
    setMessage("");

    const normalizeOptional = (value) => {
      if (value === null || value === undefined) {
        return null;
      }
      const trimmed = String(value).trim();
      return trimmed.length ? trimmed : null;
    };

    const payload = {
      ...registerForm,
      capacity_people: registerForm.capacity_people
        ? Number(registerForm.capacity_people)
        : null,
      organization_name: normalizeOptional(registerForm.organization_name),
      donor_type: normalizeOptional(registerForm.donor_type),
      address: normalizeOptional(registerForm.address),
      registration_no: normalizeOptional(registerForm.registration_no),
      vehicle_type: normalizeOptional(registerForm.vehicle_type),
      license_no: normalizeOptional(registerForm.license_no),
      service_area: normalizeOptional(registerForm.service_area),
    };

    const result = await onRegister(payload);
    setMessage(result.message);
    if (result.ok) {
      setMode("login");
      setRegisterForm(initialRegister);
    }
    setLoading(false);
  };

  return (
    <div className="auth-page">
      <div className="bg-shape one" />
      <div className="bg-shape two" />
      <div className="auth-card glass">
        <p className="eyebrow">Community Logistics</p>
        <h1>Food Share Platform</h1>
        <p className="muted">
          Reduce food waste through coordinated donor, receiver, volunteer, and admin workflows.
        </p>

        <div className="tabs">
          <button
            className={`tab ${mode === "login" ? "active" : ""}`}
            onClick={() => setMode("login")}
          >
            Login
          </button>
          <button
            className={`tab ${mode === "register" ? "active" : ""}`}
            onClick={() => setMode("register")}
          >
            Register
          </button>
        </div>

        {message && (
          <p className={message.toLowerCase().includes("success") ? "success-text" : "error-text"}>
            {message}
          </p>
        )}

        {mode === "login" ? (
          <form className="grid-form" onSubmit={handleLoginSubmit}>
            <label>
              Email
              <input
                type="email"
                value={loginForm.email}
                onChange={(event) =>
                  setLoginForm((prev) => ({ ...prev, email: event.target.value }))
                }
                required
              />
            </label>
            <label>
              Password
              <input
                type="password"
                value={loginForm.password}
                onChange={(event) =>
                  setLoginForm((prev) => ({ ...prev, password: event.target.value }))
                }
                required
              />
            </label>
            <button className="btn" type="submit" disabled={loading}>
              {loading ? "Signing in..." : "Sign In"}
            </button>
          </form>
        ) : (
          <form className="grid-form" onSubmit={handleRegisterSubmit}>
            <label>
              Full Name
              <input
                value={registerForm.full_name}
                onChange={(event) =>
                  setRegisterForm((prev) => ({ ...prev, full_name: event.target.value }))
                }
                required
              />
            </label>
            <label>
              Email
              <input
                type="email"
                value={registerForm.email}
                onChange={(event) =>
                  setRegisterForm((prev) => ({ ...prev, email: event.target.value }))
                }
                required
              />
            </label>
            <label>
              Phone
              <input
                value={registerForm.phone}
                onChange={(event) =>
                  setRegisterForm((prev) => ({ ...prev, phone: event.target.value }))
                }
                required
              />
            </label>
            <label>
              Password
              <input
                type="password"
                value={registerForm.password}
                onChange={(event) =>
                  setRegisterForm((prev) => ({ ...prev, password: event.target.value }))
                }
                required
              />
            </label>
            <label>
              Role
              <select
                value={registerForm.role_name}
                onChange={(event) =>
                  setRegisterForm((prev) => ({ ...prev, role_name: event.target.value }))
                }
              >
                <option value="donor">Donor</option>
                <option value="receiver">Receiver</option>
                <option value="volunteer">Volunteer</option>
              </select>
            </label>

            {(registerForm.role_name === "donor" || registerForm.role_name === "receiver") && (
              <label>
                Address
                <input
                  value={registerForm.address}
                  onChange={(event) =>
                    setRegisterForm((prev) => ({ ...prev, address: event.target.value }))
                  }
                  required
                />
              </label>
            )}

            {registerForm.role_name === "donor" && (
              <>
                <label>
                  Donor Type
                  <select
                    value={registerForm.donor_type}
                    onChange={(event) =>
                      setRegisterForm((prev) => ({ ...prev, donor_type: event.target.value }))
                    }
                  >
                    <option>Restaurant</option>
                    <option>Hotel</option>
                    <option>Event</option>
                    <option>Household</option>
                  </select>
                </label>
                <label>
                  Organization Name
                  <input
                    value={registerForm.organization_name}
                    onChange={(event) =>
                      setRegisterForm((prev) => ({ ...prev, organization_name: event.target.value }))
                    }
                  />
                </label>
              </>
            )}

            {registerForm.role_name === "receiver" && (
              <>
                <label>
                  Organization Name
                  <input
                    value={registerForm.organization_name}
                    onChange={(event) =>
                      setRegisterForm((prev) => ({ ...prev, organization_name: event.target.value }))
                    }
                    required
                  />
                </label>
                <label>
                  Registration Number
                  <input
                    value={registerForm.registration_no}
                    onChange={(event) =>
                      setRegisterForm((prev) => ({ ...prev, registration_no: event.target.value }))
                    }
                  />
                </label>
                <label>
                  Capacity People
                  <input
                    type="number"
                    min="1"
                    value={registerForm.capacity_people}
                    onChange={(event) =>
                      setRegisterForm((prev) => ({ ...prev, capacity_people: event.target.value }))
                    }
                    required
                  />
                </label>
              </>
            )}

            {registerForm.role_name === "volunteer" && (
              <>
                <label>
                  Vehicle Type
                  <select
                    value={registerForm.vehicle_type}
                    onChange={(event) =>
                      setRegisterForm((prev) => ({ ...prev, vehicle_type: event.target.value }))
                    }
                  >
                    <option>Bike</option>
                    <option>Car</option>
                    <option>Van</option>
                  </select>
                </label>
                <label>
                  License Number
                  <input
                    value={registerForm.license_no}
                    onChange={(event) =>
                      setRegisterForm((prev) => ({ ...prev, license_no: event.target.value }))
                    }
                  />
                </label>
                <label>
                  Service Area
                  <input
                    value={registerForm.service_area}
                    onChange={(event) =>
                      setRegisterForm((prev) => ({ ...prev, service_area: event.target.value }))
                    }
                  />
                </label>
              </>
            )}

            <button className="btn" type="submit" disabled={loading}>
              {loading ? "Creating account..." : "Register"}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
