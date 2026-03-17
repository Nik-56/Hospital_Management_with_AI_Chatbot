import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { HeartPulse, User, Mail, Lock, Phone, Calendar } from 'lucide-react';
import api from '../api/axios';
import toast from 'react-hot-toast';

const Register = () => {
  const [step, setStep] = useState(1);
  const [formData, setFormData] = useState({
    full_name: '',
    email: '',
    password: '',
    date_of_birth: '',
    contact_number: ''
  });
  const [otp, setOtp] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleInputChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const submitRegistration = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      await api.post('/patients/register', formData);
      toast.success('OTP sent to your email. Please verify.');
      setStep(2);
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Registration failed');
    } finally {
      setLoading(false);
    }
  };

  const verifyOTP = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      await api.post('/patients/verify-otp', {
        email: formData.email,
        otp: otp
      });
      toast.success('Registration successful! Please login.');
      navigate('/login');
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Invalid OTP');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4 bg-[url('https://grainy-gradients.vercel.app/noise.svg')] bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-slate-900 via-slate-900 to-slate-950 bg-blend-overlay">
      <div className="w-full max-w-lg p-8 rounded-2xl glass-panel relative overflow-hidden">
        <div className="absolute top-0 right-0 w-32 h-32 bg-brand-500/10 rounded-full blur-3xl -translate-y-1/2 translate-x-1/2" />
        
        <div className="text-center mb-8 relative z-10">
          <div className="inline-flex items-center justify-center w-12 h-12 rounded-xl bg-gradient-to-br from-brand-500 to-indigo-600 mb-4">
             <HeartPulse className="h-6 w-6 text-white" />
          </div>
          <h1 className="text-2xl font-bold text-white">Patient Registration</h1>
          <p className="text-slate-400 mt-2">
            {step === 1 ? 'Create your new account' : 'Verify your email'}
          </p>
        </div>

        {step === 1 ? (
          <form onSubmit={submitRegistration} className="space-y-4 relative z-10">
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-1.5">Full Name</label>
              <div className="relative">
                <User className="absolute inset-y-0 left-0 pl-3 h-full w-8 text-slate-500 pointer-events-none" />
                <input
                  name="full_name"
                  required
                  value={formData.full_name}
                  onChange={handleInputChange}
                  className="w-full pl-10 pr-4 py-2.5 bg-slate-800/50 border border-slate-700/50 rounded-xl focus:ring-2 focus:ring-brand-500 text-slate-200 outline-none"
                  placeholder="John Doe"
                />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-300 mb-1.5">Email</label>
              <div className="relative">
                <Mail className="absolute inset-y-0 left-0 pl-3 h-full w-8 text-slate-500 pointer-events-none" />
                <input
                  type="email"
                  name="email"
                  required
                  value={formData.email}
                  onChange={handleInputChange}
                  className="w-full pl-10 pr-4 py-2.5 bg-slate-800/50 border border-slate-700/50 rounded-xl focus:ring-2 focus:ring-brand-500 text-slate-200 outline-none"
                  placeholder="john@example.com"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-1.5">Date of Birth</label>
                <div className="relative">
                  <Calendar className="absolute inset-y-0 left-0 pl-3 h-full w-8 text-slate-500 pointer-events-none" />
                  <input
                    type="date"
                    name="date_of_birth"
                    required
                    value={formData.date_of_birth}
                    onChange={handleInputChange}
                    className="w-full pl-10 pr-2 py-2.5 bg-slate-800/50 border border-slate-700/50 rounded-xl focus:ring-2 focus:ring-brand-500 text-slate-200 outline-none"
                    style={{ colorScheme: 'dark' }}
                  />
                </div>
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-1.5">Phone Number</label>
                <div className="relative">
                  <Phone className="absolute inset-y-0 left-0 pl-3 h-full w-8 text-slate-500 pointer-events-none" />
                  <input
                    name="contact_number"
                    required
                    value={formData.contact_number}
                    onChange={handleInputChange}
                    className="w-full pl-10 pr-4 py-2.5 bg-slate-800/50 border border-slate-700/50 rounded-xl focus:ring-2 focus:ring-brand-500 text-slate-200 outline-none"
                    placeholder="+1 234 567 890"
                  />
                </div>
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-300 mb-1.5">Password</label>
              <div className="relative">
                <Lock className="absolute inset-y-0 left-0 pl-3 h-full w-8 text-slate-500 pointer-events-none" />
                <input
                  type="password"
                  name="password"
                  required
                  value={formData.password}
                  onChange={handleInputChange}
                  className="w-full pl-10 pr-4 py-2.5 bg-slate-800/50 border border-slate-700/50 rounded-xl focus:ring-2 focus:ring-brand-500 text-slate-200 outline-none"
                  placeholder="StrongPass123!"
                />
              </div>
              <p className="text-xs text-slate-500 mt-2">Must contain uppercase, lowercase, number, and special character.</p>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-gradient-to-r from-brand-600 to-indigo-600 hover:from-brand-500 hover:to-indigo-500 text-white font-medium py-3 rounded-xl mt-6 transition-all"
            >
              {loading ? 'Sending OTP...' : 'Register'}
            </button>
          </form>
        ) : (
          <form onSubmit={verifyOTP} className="space-y-4 relative z-10">
            <div className="text-center mb-6">
              <div className="text-slate-300 bg-slate-800 px-4 py-2 rounded-lg inline-block text-sm">
                OTP sent to <span className="font-semibold text-white">{formData.email}</span>
              </div>
            </div>
            
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-1.5 text-center">Enter 6-digit OTP</label>
              <input
                type="text"
                required
                maxLength="6"
                value={otp}
                onChange={(e) => setOtp(e.target.value)}
                className="w-full text-center tracking-[0.5em] text-2xl py-3 bg-slate-800/80 border border-slate-700/50 rounded-xl focus:ring-2 focus:ring-brand-500 text-white outline-none font-mono"
                placeholder="000000"
              />
            </div>

            <button
              type="submit"
              disabled={loading || otp.length < 6}
              className="w-full bg-emerald-600 hover:bg-emerald-500 text-white font-medium py-3 rounded-xl transition-all disabled:opacity-50 mt-4"
            >
              {loading ? 'Verifying...' : 'Verify OTP & Complete Registration'}
            </button>
            <button
              type="button"
              onClick={() => setStep(1)}
              className="w-full text-slate-400 hover:text-white text-sm py-2"
            >
              Back to correct email
            </button>
          </form>
        )}
        
        {step === 1 && (
          <p className="mt-8 text-center text-sm text-slate-400 relative z-10">
            Already have an account?{' '}
            <Link to="/login" className="font-semibold text-brand-400 hover:text-brand-300 transition-colors">
              Sign in
            </Link>
          </p>
        )}
      </div>
    </div>
  );
};

export default Register;
