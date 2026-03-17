import React, { useState, useEffect } from 'react';
import { User, Calendar, Plus, MapPin, Search, Clock } from 'lucide-react';
import api from '../../api/axios';
import { Link } from 'react-router-dom';

const PatientDashboard = () => {
  const [appointments, setAppointments] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchAppointments = async () => {
      try {
        const response = await api.get('/appointments/');
        setAppointments(response.data);
      } catch (err) {
        console.error('Failed to load apps');
      } finally {
        setLoading(false);
      }
    };
    fetchAppointments();
  }, []);

  const upcoming = appointments.filter(a => a.status === 'scheduled');

  return (
    <div className="space-y-8">
      
      {/* Welcome Banner */}
      <div className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-brand-900 to-indigo-900 p-8 border border-brand-500/20 shadow-xl shadow-brand-900/50">
        <div className="absolute right-0 top-0 w-64 h-64 bg-brand-500/30 rounded-full blur-3xl -translate-y-1/2 translate-x-1/2" />
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-white mb-2 tracking-tight">Welcome back!</h1>
            <p className="text-indigo-200">How are you feeling today? Find specialists and book appointments instantly.</p>
          </div>
          <Link 
            to="/patient/search-doctors"
            className="mt-6 md:mt-0 inline-flex flex-shrink-0 items-center justify-center px-6 py-3 bg-white hover:bg-slate-100 text-brand-700 font-semibold rounded-xl transition-all shadow-lg hover:shadow-white/20 hover:-translate-y-0.5"
          >
            <Search className="h-5 w-5 mr-2" />
             Find a Doctor
          </Link>
        </div>
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        
        {/* Left Column: Upcoming Appointments */}
        <div className="lg:col-span-2 space-y-6">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-semibold text-slate-100">Your Upcoming Appointments</h2>
            <Link to="/patient/appointments" className="text-sm font-medium text-brand-400 hover:text-brand-300">View all &rarr;</Link>
          </div>

          {loading ? (
            <div className="glass-panel p-8 text-center rounded-2xl animate-pulse text-slate-500">Loading appointments...</div>
          ) : upcoming.length === 0 ? (
            <div className="glass-panel p-8 text-center rounded-2xl border-dashed border-2 border-slate-700">
               <div className="w-16 h-16 bg-slate-800 rounded-full flex items-center justify-center mx-auto mb-4">
                 <Calendar className="h-8 w-8 text-slate-500" />
               </div>
               <h3 className="text-lg font-medium text-slate-300">No scheduled appointments</h3>
               <p className="text-slate-500 mt-1">You're all caught up for now.</p>
            </div>
          ) : (
            <div className="space-y-4">
              {upcoming.slice(0, 3).map((apt) => (
                <div key={apt.id} className="glass-panel p-5 rounded-2xl flex items-center justify-between group hover:bg-slate-800/80 transition-all border-l-4 border-l-brand-500">
                  <div className="flex items-center space-x-4">
                    <div className="bg-slate-800 p-3 rounded-xl border border-slate-700">
                      <User className="h-6 w-6 text-indigo-400" />
                    </div>
                    <div>
                      <h4 className="font-semibold text-slate-200">Consultation</h4>
                      <p className="text-sm text-slate-400 flex items-center mt-1">
                        <Clock className="h-3 w-3 mr-1 inline" />
                        {new Date(apt.appointment_time).toLocaleString('en-US', { disable12Hour: true, month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })}
                      </p>
                    </div>
                  </div>
                  <div>
                    <span className="bg-emerald-500/10 text-emerald-400 text-xs font-semibold px-3 py-1 rounded-full border border-emerald-500/20">
                      Confirmed
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Right Column: Quick Actions & Tips */}
        <div className="space-y-6">
          <div className="glass-panel p-6 rounded-2xl">
            <h3 className="font-semibold text-slate-100 mb-4">Quick Actions</h3>
            <div className="space-y-3">
              <Link to="/patient/history" className="flex items-center w-full p-3 rounded-xl bg-slate-800/50 hover:bg-slate-700/50 text-slate-300 transition-colors border border-slate-700/50">
                <div className="bg-blue-500/10 p-2 rounded-lg mr-3">
                  <Clock className="h-4 w-4 text-blue-400" />
                </div>
                View Medical History
              </Link>
            </div>
          </div>

          <div className="rounded-2xl bg-gradient-to-br from-slate-800 to-slate-900 border border-slate-700 p-6 shadow-inner">
            <h3 className="font-semibold text-slate-200 mb-2 flex items-center">
              <MapPin className="h-4 w-4 mr-2 text-amber-400" /> Need Help?
            </h3>
            <p className="text-sm text-slate-400 leading-relaxed">
              Use our AI Chat Assistant located at the bottom right of the screen for quick insights into your records or common medical questions.
            </p>
          </div>
        </div>

      </div>
    </div>
  );
};

export default PatientDashboard;
