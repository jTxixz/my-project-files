export default function Hero({ t, onOpenFirstAid }) {
  return (
    <section className="bg-slate-900 text-white py-16 md:py-24 px-4 md:px-8">
      <div className="max-w-7xl mx-auto text-center w-full flex flex-col items-center">
        <h1 className="text-4xl md:text-6xl font-black tracking-tight mb-6">
          {t.heroTitle}
        </h1>
        <p className="text-lg md:text-xl font-medium text-slate-300 max-w-2xl mx-auto mb-10">
          {t.heroSub}
        </p>
        <button 
          onClick={onOpenFirstAid}
          className="bg-red-600 hover:bg-red-700 text-white font-bold text-sm md:text-base tracking-wider uppercase px-8 py-4 rounded-full shadow-lg transition-colors outline-none flex items-center gap-2"
        >
          {t.heroCta}
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M14 5l7 7m0 0l-7 7m7-7H3"></path>
          </svg>
        </button>
      </div>
    </section>
  );
}
