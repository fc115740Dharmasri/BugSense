import { ShieldCheck } from "lucide-react";

function OtpVerificationStep({
  email,
  devOtp,
  otpInput,
  onOtpChange,
  onVerify,
  onResend,
  onBack,
  message,
  submitLabel = "Verify OTP",
  submitting = false,
  resending = false,
}) {
  return (
    <form onSubmit={onVerify}>
      <div className="auth-message">
        Enter the 6-digit verification code sent to <strong>{email}</strong>.
        {devOtp ? (
          <>
            <br />
            <small>Local Dev OTP: {devOtp}</small>
          </>
        ) : null}
      </div>

      <div className="form-group">
        <label>6-Digit OTP *</label>
        <div className="auth-input">
          <ShieldCheck size={17} />
          <input
            type="text"
            inputMode="numeric"
            maxLength={6}
            placeholder="Enter 6-digit OTP"
            value={otpInput}
            onChange={(e) =>
              onOtpChange(e.target.value.replace(/\D/g, "").slice(0, 6))
            }
            required
          />
        </div>
      </div>

      {message && <div className="auth-message">{message}</div>}

      <button type="submit" className="auth-button" disabled={submitting}>
        {submitting ? "Verifying..." : submitLabel}
      </button>

      <div style={{ display: "flex", gap: 10, marginTop: 12 }}>
        <button
          type="button"
          className="cancel-button"
          style={{ flex: 1 }}
          onClick={onResend}
          disabled={resending || submitting}
        >
          {resending ? "Sending..." : "Resend OTP"}
        </button>
        <button
          type="button"
          className="cancel-button"
          style={{ flex: 1 }}
          onClick={onBack}
          disabled={submitting}
        >
          Back
        </button>
      </div>
    </form>
  );
}

export default OtpVerificationStep;
