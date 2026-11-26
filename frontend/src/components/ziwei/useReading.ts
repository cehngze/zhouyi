import { useEffect, useState } from 'react';
import { readableError } from '@/api/interpretation';

// key 标识本次记录或检索词，改变时立即隐藏旧值并取消在途请求。
export function useReading<K extends string | number, T>(
  load: (key: K, signal: AbortSignal) => Promise<T>,
  key: K,
) {
  const [state, setState] = useState<{key: K; value?: T; error?: string}>();
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setState(undefined);
    load(key, controller.signal).then(value => {
      if (!controller.signal.aborted) setState({key, value});
    }).catch(error => {
      if (!controller.signal.aborted) setState({key, error: readableError(error)});
    });
    return () => controller.abort();
  }, [key, load, revision]);
  return {...(state?.key === key ? state : {}), reload: () => setRevision(v => v + 1)};
}
