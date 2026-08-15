/* ============================================================
   引擎数据 Hook
   ============================================================ */
import { useEffect } from 'react';
import { useAppStore } from '@/store/appStore';

export function useEngines() {
  const { engines, enginesLoading, loadEngines, activeSection, setActiveSection, getFilteredEngines, selectEngine } = useAppStore();

  useEffect(() => {
    if (engines.length === 0 && !enginesLoading) {
      loadEngines();
    }
  }, [engines.length, enginesLoading, loadEngines]);

  return {
    engines: getFilteredEngines(),
    allEngines: engines,
    loading: enginesLoading,
    activeSection,
    setActiveSection,
    selectEngine,
  };
}
