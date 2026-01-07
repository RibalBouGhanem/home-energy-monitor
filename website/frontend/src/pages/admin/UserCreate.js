import React, { useState } from "react";
import api from "../../api/axios";
import "../../styles/UserCreate.css";

export default function UserCreate() {
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [phoneNumber, setPhoneNumber] = useState("");

  const [error, setError] = useState("");
  const [statusMsg, setStatusMsg] = useState("");

  const resetFields = () => {
    setEmail("");
    setName("");
    setPassword("");
    setPhoneNumber("");
  }
  
  const submit = async (e) => {
    e.preventDefault();
    setError("");

    try {
      const actorEmail = JSON.parse(localStorage.getItem("user")).email;
console.log()
      await api.post("/api/accounts", { email, name, password, phoneNumber}, {headers : { 'x-user-email': actorEmail }});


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
      <h1>Create User</h1>

      <form className="create-user-form" onSubmit={submit}>
        <input
          placeholder="Full name"
          value={name}
          onChange={(e) => setName(e.target.value)}
        />

        <input
          placeholder="Email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />

        <input
          placeholder="Password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
        
        <input
          placeholder="Phone Number"
          value={phoneNumber}
          onChange={(e) => setPhoneNumber(e.target.value)}
        />

        <button className="post" type="submit">Create</button>

        {error && <p className={`submit-msg ${error}`}>{statusMsg}</p>}
      </form>
    </div>
  );
}
