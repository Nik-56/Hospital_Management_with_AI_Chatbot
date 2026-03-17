import React from 'react';
import { Calendar, Users } from 'lucide-react';

const ReceptionistDashboard = () => {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Receptionist Console</h1>
          <p className="text-slate-400 text-sm mt-1">Hospital queue and appointment management</p>
        </div>
      </div>
      
      <div className="glass-panel p-8 rounded-2xl flex flex-col items-center justify-center border border-slate-700 min-h-[400px] relative overflow-hidden">
        <div className="absolute top-0 right-0 w-64 h-64 bg-slate-500/10 rounded-full blur-3xl -translate-y-1/2 translate-x-1/2" />
        <div className="w-20 h-20 bg-slate-800 rounded-full flex items-center justify-center mb-6 shadow-xl shadow-slate-900/50">
          <Users className="h-10 w-10 text-slate-400" />
        </div>
        <h2 className="text-xl font-semibold text-slate-200">Queue Management</h2>
        <p className="text-slate-500 mt-2 text-center max-w-sm">
          All doctors are currently available. No pending queues at the moment.
        </p>
      </div>
    </div>
  );
};

export default ReceptionistDashboard;
