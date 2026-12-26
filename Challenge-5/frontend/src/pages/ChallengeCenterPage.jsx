import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Stage4ChallengePanel from "../components/Stage4ChallengePanel";
import { useAuth } from "../context/AuthContext";
import api from "../services/api";

export default function ChallengeCenterPage() {
  const { user } = useAuth();
  const isParticipant = user?.role?.name === "CTF_PARTICIPANT";
  const [data, setData] = useState(null);
  const [globalFlag, setGlobalFlag] = useState("");
  const [globalFeedback, setGlobalFeedback] = useState(null);
  const [submittingGlobal, setSubmittingGlobal] = useState(false);

  const loadChallenges = async () => {
    const res = await api.get("/challenges");
    setData(res.data);
  };

  useEffect(() => {
    loadChallenges().catch(() => {});
  }, []);

  const handleGlobalFlagSubmit = async (e) => {
    e.preventDefault();
    setSubmittingGlobal(true);
    setGlobalFeedback(null);
    try {
      const res = await api.post("/challenges/global-flag", { flag: globalFlag });
      setGlobalFeedback(res.data);
      if (res.data.correct) {
        setGlobalFlag("");
      }
      await loadChallenges();
    } catch (err) {
      setGlobalFeedback({
        correct: false,
        message: err.response?.data?.detail || "Global flag verification failed.",
      });
    } finally {
      setSubmittingGlobal(false);
    }
  };

  if (!data) {
    return <div className="card">{isParticipant ? "Loading Investigation Notes..." : "Loading Challenge Center..."}</div>;
  }

  if (isParticipant) {
    const unlockedNotes = data.stages.filter((s) => s.is_completed && s.clue);

    return (
      <div>
        <div className="page-header">
          <div>
            <h1>Investigation Notes</h1>
            <p>Review authorized findings recorded during your CRM workspace activity.</p>
          </div>
          <Link to="/customers" className="btn btn-primary" style={{ textDecoration: "none" }}>
            Open Customers
          </Link>
        </div>

        <div className="card">
          <div className="card-title">
            <span>Recorded Notes</span>
          </div>
          {unlockedNotes.length === 0 ? (
            <div style={{ color: "#64748b", fontSize: "13.5px" }}>
              No investigation notes available yet.
            </div>
          ) : (
            <div className="stage-list">
              {unlockedNotes.map((item) => (
                <div key={item.id} className="alert alert-success" style={{ marginBottom: 0 }}>
                  <div style={{ fontWeight: 700, marginBottom: "4px" }}>
                    {item.clue.destination_module}
                  </div>
                  <div>{item.clue.clue_text}</div>
                </div>
              ))}
            </div>
          )}
        </div>

        {data.ctf_completed && (
          <div className="card" style={{ marginTop: "20px", borderColor: "#16a34a" }}>
            <div className="card-title">
              <span>Assessment Completed</span>
              <span className="badge badge-success">Verified</span>
            </div>
            <div className="alert alert-success" style={{ marginBottom: 0 }}>
              Verification complete. All required findings have been confirmed.
            </div>
          </div>
        )}

        {data.all_stages_completed && !data.ctf_completed && (
          <div className="card" style={{ marginTop: "20px" }}>
            <div className="card-title">
              <span>Final Verification</span>
            </div>
            <p style={{ fontSize: "13.5px", color: "#475569", marginBottom: "12px" }}>
              Enter the verification token discovered in the restricted employee profile to complete
              your review.
            </p>
            {globalFeedback && (
              <div className={`alert ${globalFeedback.correct ? "alert-success" : "alert-danger"}`}>
                <strong>{globalFeedback.message}</strong>
              </div>
            )}
            <form onSubmit={handleGlobalFlagSubmit} className="flag-form" style={{ marginTop: 0 }}>
              <input
                type="text"
                className="input"
                placeholder="Enter verification token"
                value={globalFlag}
                onChange={(e) => setGlobalFlag(e.target.value)}
                required
              />
              <button type="submit" className="btn btn-primary" disabled={submittingGlobal}>
                {submittingGlobal ? "Verifying..." : "Submit"}
              </button>
            </form>
          </div>
        )}
      </div>
    );
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Challenge Center</h1>
          <p>
            Track your progress across the five CRM security stages. Completed:{" "}
            <strong>
              {data.completed_count} / {data.total_count}
            </strong>
          </p>
        </div>
        <Link to="/customers" className="btn btn-primary" style={{ textDecoration: "none" }}>
          Go to Customer Search
        </Link>
      </div>

      <div className="stage-list">
        {data.stages.map((stage) => (
          <div key={stage.id} className={`stage-card ${!stage.is_unlocked ? "locked" : ""}`}>
            <div className="stage-header">
              <div className="stage-title-group">
                <span className="stage-num">Stage {stage.stage_number}</span>
                <h2 style={{ fontSize: "17px", fontWeight: 700 }}>{stage.title}</h2>
                <span className="badge badge-info">{stage.vulnerability_name}</span>
                <span className="badge badge-neutral">{stage.difficulty}</span>
              </div>

              <div>
                {!stage.is_unlocked ? (
                  <span className="badge badge-neutral">Locked / Upcoming</span>
                ) : stage.is_completed ? (
                  <span className="badge badge-success">Completed</span>
                ) : (
                  <span className="badge badge-warning">Active</span>
                )}
              </div>
            </div>

            <p style={{ fontSize: "14px", color: "#475569", marginBottom: "8px" }}>
              {stage.short_description}
            </p>
            <div style={{ fontSize: "13px", color: "#64748b" }}>
              <strong>CRM Module:</strong> {stage.crm_module} &nbsp;|&nbsp;{" "}
              <strong>Objective:</strong> {stage.objective}
            </div>

            {stage.is_completed && stage.clue && (
              <div
                className="alert alert-success"
                style={{ marginTop: "12px", marginBottom: 0, fontSize: "13.5px" }}
              >
                <div style={{ fontWeight: 700, marginBottom: "4px" }}>
                  Clue {stage.clue.clue_number} — Next Destination: Stage{" "}
                  {stage.clue.next_stage_number} ({stage.clue.destination_module})
                </div>
                <div>{stage.clue.clue_text}</div>
              </div>
            )}

            {stage.is_unlocked && user?.role?.name === "CTF_PARTICIPANT" && stage.stage_number === 4 && (
              <Stage4ChallengePanel onCompleted={loadChallenges} />
            )}
          </div>
        ))}
      </div>

      {data.ctf_completed && (
        <div className="card" style={{ marginTop: "20px", borderColor: "#16a34a" }}>
          <div className="card-title">
            <span>Global CTF Completed</span>
            <span className="badge badge-success">Verified</span>
          </div>
          <div className="alert alert-success" style={{ marginBottom: 0 }}>
            Congratulations! You have completed all five CRM security challenges and verified the
            final global flag.
          </div>
        </div>
      )}

      {data.all_stages_completed && !data.ctf_completed && (
        <div className="card" style={{ marginTop: "20px" }}>
          <div className="card-title">
            <span>Submit Final Global Flag</span>
          </div>
          <p style={{ fontSize: "13.5px", color: "#475569", marginBottom: "12px" }}>
            All five stages are complete. Enter the global flag discovered in the restricted
            Employee Directory profile to finish the CTF.
          </p>
          {globalFeedback && (
            <div className={`alert ${globalFeedback.correct ? "alert-success" : "alert-danger"}`}>
              <strong>{globalFeedback.message}</strong>
            </div>
          )}
          <form onSubmit={handleGlobalFlagSubmit} className="flag-form" style={{ marginTop: 0 }}>
            <input
              type="text"
              className="input"
              placeholder="Enter final global flag"
              value={globalFlag}
              onChange={(e) => setGlobalFlag(e.target.value)}
              required
            />
            <button type="submit" className="btn btn-primary" disabled={submittingGlobal}>
              {submittingGlobal ? "Verifying..." : "Submit Global Flag"}
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
