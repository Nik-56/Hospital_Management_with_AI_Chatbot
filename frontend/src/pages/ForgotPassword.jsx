import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { Mail, Lock, ShieldCheck } from 'lucide-react';
import api from '../api/axios';
import toast from 'react-hot-toast';

const ForgotPassword = () => {
  const [step, setStep] = useState(1);
  const [email, setEmail] = useState('');
  const [otp, setOtp] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [loading, setLoading] = useState(false);
  
  const navigate = useNavigate();

  const requestOTP = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      await api.post('/auth/forgot-password', { email });
      toast.success('If email exists, OTP sent!');
      setStep(2);
    } catch (err) {
      toast.success('If email exists, OTP sent!');
      setStep(2);
    } finally {
      setLoading(false);
    }
  };

  const resetPassword = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      await api.post('/auth/reset-password', {
        email,
        otp,
        new_password: newPassword
      });
      toast.success('Password reset successful! Please login.');
      navigate('/login');
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to reset password');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4 bg-[url('https://grainy-gradients.vercel.app/noise.svg')] bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-slate-900 via-slate-900 to-slate-950 bg-blend-overlay">
      <div className="w-full max-w-md p-8 rounded-2xl glass-panel text-center relative overflow-hidden">
        <div className="inline-flex items-center justify-center w-12 h-12 rounded-xl bg-slate-800 border border-slate-700 mb-6 relative z-10">
             <ShieldCheck className="h-6 w-6 text-brand-400" />
        </div>
        <h1 className="text-2xl font-bold text-white mb-2 relative z-10">Reset Password</h1>
        
        {step === 1 ? (
          <form onSubmit={requestOTP} className="space-y-4 mt-6 text-left relative z-10">
            <p className="text-slate-400 text-sm mb-4">Enter your email address to receive a verification code.</p>
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-1.5">Email</label>
              <div className="relative">
                <Mail className="absolute inset-y-0 left-0 pl-3 h-full w-8 text-slate-500 pointer-events-none" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full pl-10 pr-4 py-2.5 bg-slate-800/50 border border-slate-700/50 rounded-xl focus:ring-2 focus:ring-brand-500 text-slate-200 outline-none"
                  placeholder="name@example.com"
                />
              </div>
            </div>
            <button
              type="submit"
              disabled={loading}
              className="w-full bg-brand-600 hover:bg-brand-500 text-white font-medium py-3 rounded-xl transition-all"
            >
              {loading ? 'Sending...' : 'Send Reset Link'}
            </button>
          </form>
        ) : (
          <form onSubmit={resetPassword} className="space-y-4 mt-6 text-left relative z-10">
             <div className="text-slate-300 bg-slate-800 px-4 py-2 rounded-lg text-sm text-center mb-6">
                Code sent to <span className="font-semibold text-white truncate max-w-[200px] inline-block align-bottom">{email}</span>
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-1.5">Enter OTP</label>
              <input
                type="text"
                required
                maxLength="6"
                value={otp}
                onChange={(e) => setOtp(e.target.value)}
                className="w-full text-center tracking-[0.5em] text-xl py-2 bg-slate-800/80 border border-slate-700/50 rounded-xl focus:ring-2 focus:ring-brand-500 text-white outline-none font-mono"
                placeholder="000000"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-1.5 mt-4">New Password</label>
              <div className="relative">
                <Lock className="absolute inset-y-0 left-0 pl-3 h-full w-8 text-slate-500 pointer-events-none" />
                <input
                  type="password"
                  required
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  className="w-full pl-10 pr-4 py-2.5 bg-slate-800/50 border border-slate-700/50 rounded-xl focus:ring-2 focus:ring-brand-500 text-slate-200 outline-none"
                  placeholder="New strong password"
                />
              </div>
            </div>
            <button
              type="submit"
              disabled={loading || otp.length < 6}
              className="w-full bg-brand-600 hover:bg-brand-500 text-white font-medium py-3 rounded-xl transition-all mt-6"
            >
              {loading ? 'Resetting...' : 'Reset Password'}
            </button>
          </form>
        )}

        <div className="mt-8 text-sm text-slate-400 relative z-10">
          <Link to="/login" className="font-medium text-brand-400 hover:text-brand-300">
            &larr; Back to sign in
          </Link>
        </div>
      </div>
    </div>
  );
};

export default ForgotPassword;
