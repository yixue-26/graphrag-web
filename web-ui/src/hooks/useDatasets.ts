import { useEffect } from "react";
import { listDatasets } from "../api/datasets";
import { useAppStore } from "../stores/useAppStore";

/** Load the dataset list once on mount and select the first dataset. */
export function useDatasets(): void {
  const setDatasets = useAppStore((s) => s.setDatasets);
  const setDataset = useAppStore((s) => s.setDataset);
  const selectedDataset = useAppStore((s) => s.selectedDataset);

  useEffect(() => {
    let cancelled = false;
    listDatasets()
      .then((ds) => {
        if (cancelled) return;
        setDatasets(ds);
        if (ds.length && !selectedDataset) setDataset(ds[0].key);
      })
      .catch((e) => useAppStore.setState({ globalError: String(e) }));
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
}
