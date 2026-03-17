import React, { useState, useEffect } from 'react';
import { Calendar, Clock, MapPin, XCircle, Loader2 } from 'lucide-react';
import api from '../../api/axios';
import toast from 'react-hot-toast';

const Appointments = () => {
  const [appointments, setAppointments] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchAppointments();
  }, []);

  const fetchAppointments = async () => {
    try {
      const response = await api.get('/appointments/');
      // sort by appointment_time desc
      const sortedArgs = response.data.sort((a,b) => new Date(b.appointment_time) - new Date(a.appointment_time));
      setAppointments(sortedArgs);
    } catch (err) {
      toast.error('Failed to load appointments.');
    } finally {
      setLoading(false);
    }
  };

  const cancelAppointment = async (id) => {
    if (!window.confirm("Are you sure you want to cancel this appointment?")) return;
    try {
      await api.post(`/appointments/${id}/cancel`, { reason: "Patient cancelled" });
      toast.success('Appointment cancelled successfully!');
      fetchAppointments();
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to cancel appointment. Must be 4 hrs in advance.');
    }
  };

  if (loading) return <div className="flex justify-center py-20"><Loader2 className="animate-spin h-8 w-8 text-brand-500" /></div>;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">My Appointments</h1>
        <p className="text-slate-400 text-sm mt-1">Manage all your scheduled and past visits.</p>
      </div>
      
      {appointments.length === 0 ? (
        <div className="glass-panel p-10 text-center rounded-2xl flex flex-col items-center border border-slate-700">
           <Calendar className="h-12 w-12 text-slate-500 mb-4" />
           <p className="text-slate-300 font-medium">No appointments found</p>
           <p className="text-slate-500 text-sm mt-1">You haven't booked any visits yet.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {appointments.map(apt => {
            const isPast = new Date(apt.appointment_time) < new Date();
            const displayStatus = (isPast && apt.status === 'scheduled') ? 'expired' : apt.status;

            return (
            <div key={apt.id} className={`glass-panel rounded-2xl p-6 border transition-colors ${isPast ? 'border-slate-800 opacity-75' : 'border-slate-700/50 hover:border-brand-500/30'}`}>
              <div className="flex justify-between items-start mb-4">
                 <div>
                    <span className={`text-xs font-bold px-2.5 py-1 rounded-full uppercase tracking-wider ${
                      displayStatus === 'scheduled' ? 'bg-indigo-500/10 text-indigo-400 border border-indigo-500/20' :
                      displayStatus === 'completed' ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20' :
                      displayStatus === 'in_progress' ? 'bg-amber-500/10 text-amber-400 border border-amber-500/20' :
                      displayStatus === 'expired' ? 'bg-slate-500/10 text-slate-400 border border-slate-500/20' :
                      'bg-red-500/10 text-red-400 border border-red-500/20'
                    }`}>
                      {displayStatus.replace('_', ' ')}
                    </span>
                 </div>
                 {displayStatus === 'scheduled' && !isPast && (
                    <button onClick={() => cancelAppointment(apt.id)} className="text-red-400 hover:text-red-300 transition-colors p-1" title="Cancel Appointment">
                       <XCircle className="h-5 w-5" />
                    </button>
                 )}
              </div>
              
              <div className="space-y-3 mb-6">
                 <div className="flex items-center text-slate-200 font-medium">
                    <Calendar className="w-4 h-4 mr-2 text-brand-400" />
                    {new Date(apt.appointment_time).toLocaleDateString('en-US', { weekday: 'short', month: 'long', day: 'numeric', year: 'numeric' })}
                 </div>
                 <div className="flex items-center text-slate-300">
                    <Clock className="w-4 h-4 mr-2 text-brand-400" />
                    {new Date(apt.appointment_time).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })} 
                    <span className="text-slate-500 text-sm ml-2">(Pos: {apt.queue_position || 'N/A'})</span>
                 </div>
              </div>

              <div className="pt-4 border-t border-slate-700/50 flex items-center justify-between text-sm">
                 <span className="text-slate-400 flex items-center"><MapPin className="h-4 w-4 mr-1 text-slate-500" />  Main Clinic</span>
              </div>
            </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
export default Appointments;
