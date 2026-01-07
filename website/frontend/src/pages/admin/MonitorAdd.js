import React, { useState } from "react";
import api from "../../api/axios";
import "../../styles/UserCreate.css";
import SearchableSelect from "../../components/SearchableSelect";

export default function MonitorAdd() {
	const [email, setEmail] = useState("");
	const [location, setLocation] = useState("");
	const [status, setStatus] = useState("Online");
	const [monitorType, setMonitorType] = useState("");

	const [error, setError] = useState("");
	const [statusMsg, setStatusMsg] = useState("");

	const statusOptions = ["Online", "Offline", "Maintenance"];

	const resetFields = () => {
		setEmail("");
		setLocation("");
        setStatus("Online");
		setMonitorType("");
	};

	const submit = async (e) => {
		e.preventDefault();
		setError("");

		try {
			// console.log(email, location, status, monitorType);
			const currentUser = JSON.parse(localStorage.getItem("user"));
			await api.post(
				"/api/monitors",
				{ email, location, status, monitorType},
				{ headers: { "x-user-email": currentUser.email } }
			);

			setError("success");
			setStatusMsg("User created successfully");

			resetFields();
		} catch (err) {
			setError("error");
			setStatusMsg("Failed to create user", err.json);
		}
	};

	return (
		<div className="create-user-page">
			<h1>Add Monitor</h1>

			<form className="create-user-form" onSubmit={submit}>
				<div className="form-group">
					<label>Email</label>
					<input
						placeholder="Email"
						value={email}
						onChange={(e) => setEmail(e.target.value)}
					/>
				</div>

				<div className="form-group">
					<label>Location</label>
					<input
						placeholder="Location"
						value={location}
						onChange={(e) => setLocation(e.target.value)}
					/>
				</div>
                
                <div className="form-group">
					<SearchableSelect
						label="Status"
						value={status}
						onChange={setStatus}
						options={statusOptions}
						placeholder="Select status"
						searchable={false}
						allowAll={false}
					/>
				</div>

                
				<div className="form-group">
					<label>Monitor Type</label>
					<input
						placeholder="Monitor Type"
						value={monitorType}
						onChange={(e) => setMonitorType(e.target.value)}
					/>
				</div>
					<button className="post" type="submit">Add</button>

				{error && <p className={`submit-msg ${error}`}>{statusMsg}</p>}
			</form>
		</div>
	);
}
