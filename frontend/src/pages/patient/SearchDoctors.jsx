import React, { useState, useEffect } from 'react';
import { Search, MapPin, Clock, Calendar as CalendarIcon, Loader2, Star } from 'lucide-react';
import api from '../../api/axios';
import toast from 'react-hot-toast';

const SearchDoctors = () => {
  const [doctors, setDoctors] = useState([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [bookingDoc, setBookingDoc] = useState(null);
  const [appointmentDate, setAppointmentDate] = useState('');
  const [appointmentTime, setAppointmentTime] = useState('');

  useEffect(() => {
    fetchDoctors();
  }, []);

  const fetchDoctors = async (query = '') => {
    setLoading(true);
    try {
      const url = query ? `/doctors/search?search=${query}` : '/doctors/search';
      const response = await api.get(url);
      setDoctors(response.data);
    } catch (err) {
      toast.error('Failed to search doctors');
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = (e) => {
    e.preventDefault();
    fetchDoctors(search);
  };

  const handleBook = async (e) => {
    e.preventDefault();
    if (!appointmentDate || !appointmentTime) {
      toast.error('Please select date and time');
      return;
    }

    try {
      // Backend expects: "2023-10-25T14:30:00"
      const dateTimeString = `${appointmentDate}T${appointmentTime}:00`;
      
      await api.post('/appointments/book', {
        doctor_id: bookingDoc.id,
        appointment_time: dateTimeString
      });
      
      toast.success('Appointment booked successfully!');
      setBookingDoc(null);
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to book appointment');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Find exactly what you need</h1>
          <p className="text-slate-400 text-sm mt-1">Search our network of top specialists</p>
        </div>
        
        <form onSubmit={handleSearch} className="relative w-full md:w-96">
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by name or specialty..."
            className="w-full pl-10 pr-4 py-2.5 bg-slate-800/80 border border-slate-700/50 rounded-xl focus:ring-2 focus:ring-brand-500 text-slate-200 outline-none backdrop-blur-sm"
          />
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-slate-500" />
          <button type="submit" className="hidden"></button>
        </form>
      </div>

      {loading ? (
        <div className="flex justify-center py-20"><Loader2 className="animate-spin h-8 w-8 text-brand-500" /></div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {doctors.map(doc => (
            <div key={doc.id} className="glass-panel rounded-2xl p-6 flex flex-col h-full border hover:border-brand-500/50 transition-colors">
              <div className="flex justify-between items-start mb-4">
                <div className="w-16 h-16 bg-slate-800 rounded-full flex items-center justify-center border border-slate-700">
                   <span className="text-xl font-bold text-slate-300">
                     {doc.full_name.split(' ').map(n => n[0]).join('')}
                   </span>
                </div>
                <div className="bg-brand-500/10 text-brand-400 text-xs font-bold px-2.5 py-1 rounded-full flex items-center">
                  <Star className="h-3 w-3 mr-1 fill-brand-400" /> 4.9
                </div>
              </div>
              
              <h3 className="text-xl font-bold text-white">{doc.full_name}</h3>
              <p className="text-brand-400 font-medium text-sm mb-4">{doc.specialization || 'General Practitioner'}</p>
              
              <div className="space-y-2 mb-6 flex-1">
                <div className="flex items-center text-slate-400 text-sm">
                  <Clock className="w-4 h-4 mr-2 text-slate-500" />
                  ~{doc.avg_consultation_time_minutes} min avg. wait
                </div>
                <div className="flex items-center text-slate-400 text-sm">
                  <MapPin className="w-4 h-4 mr-2 text-slate-500" />
                  Apollo Main Campus, Wing A
                </div>
              </div>
              
              <button 
                onClick={() => setBookingDoc(doc)}
                className="w-full py-2.5 bg-slate-800 hover:bg-brand-600 text-white rounded-xl transition-colors font-medium border border-slate-700 hover:border-transparent mt-full"
              >
                Book Visit
              </button>
            </div>
          ))}

          {doctors.length === 0 && (
            <div className="col-span-full py-20 text-center">
              <div className="w-16 h-16 bg-slate-800 rounded-full flex items-center justify-center mx-auto mb-4">
                <Search className="h-8 w-8 text-slate-500" />
              </div>
              <p className="text-lg text-slate-300 font-medium">No doctors found fitting that criteria.</p>
              <button onClick={() => {setSearch(''); fetchDoctors('');}} className="text-brand-400 mt-2 hover:underline">Clear Search</button>
            </div>
          )}
        </div>
      )}

      {/* Booking Modal */}
      {bookingDoc && (
        <div className="fixed inset-0 bg-slate-900/80 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="glass-panel border border-slate-700 w-full max-w-md rounded-2xl p-6 relative overflow-hidden">
            <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-brand-500 to-indigo-500"></div>
            
            <h2 className="text-xl font-bold text-white mb-1">Book Appointment</h2>
            <p className="text-slate-400 text-sm mb-6">Booking a slot with <span className="font-semibold text-brand-400">{bookingDoc.full_name}</span></p>

            <form onSubmit={handleBook} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-1.5">Date</label>
                <input
                  type="date"
                  required
                  value={appointmentDate}
                  onChange={(e) => setAppointmentDate(e.target.value)}
                  min={new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().split('T')[0]}
                  className="w-full px-4 py-2.5 bg-slate-800/50 border border-slate-700/50 rounded-xl focus:ring-2 focus:ring-brand-500 text-slate-200 outline-none"
                  style={{ colorScheme: 'dark' }}
                />
              </div>
              <div>
                 <label className="block text-sm font-medium text-slate-300 mb-1.5">Time</label>
                 <input
                  type="time"
                  required
                  value={appointmentTime}
                  onChange={(e) => setAppointmentTime(e.target.value)}
                  className="w-full px-4 py-2.5 bg-slate-800/50 border border-slate-700/50 rounded-xl focus:ring-2 focus:ring-brand-500 text-slate-200 outline-none"
                  style={{ colorScheme: 'dark' }}
                />
              </div>

              <div className="flex gap-3 justify-end mt-8">
                <button
                  type="button"
                  onClick={() => setBookingDoc(null)}
                  className="px-4 py-2 text-slate-300 hover:text-white hover:bg-slate-800 rounded-lg transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-6 py-2 bg-gradient-to-r from-brand-600 to-indigo-600 hover:from-brand-500 hover:to-indigo-500 text-white rounded-lg shadow-lg font-medium transition-colors"
                >
                  Confirm Booking
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default SearchDoctors;
