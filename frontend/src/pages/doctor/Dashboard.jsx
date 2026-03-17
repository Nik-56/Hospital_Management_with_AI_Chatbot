import React from 'react';
import { Calendar, User, Clock, CheckCircle, XCircle } from 'lucide-react';

const DoctorDashboard = () => {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Doctor Dashboard</h1>
          <p className="text-slate-400 text-sm mt-1">Manage your appointments and consultations</p>
        </div>
      </div>
      
      <div className="glass-panel p-8 rounded-2xl flex flex-col items-center justify-center border-dashed border-2 border-slate-700 min-h-[400px]">
        <div className="w-20 h-20 bg-brand-500/10 rounded-full flex items-center justify-center mb-6 shadow-xl shadow-brand-500/20">
          <Calendar className="h-10 w-10 text-brand-400" />
        </div>
        <h2 className="text-xl font-semibold text-slate-200">No appointments today</h2>
        <p className="text-slate-500 mt-2 text-center max-w-sm">
          You currently have no scheduled appointments for today. Enjoy your day!
        </p>
      </div>
    </div>
  );
};

export default DoctorDashboard;
