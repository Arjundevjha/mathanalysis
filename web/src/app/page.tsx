import analyticsData from "@/data/analytics.json";
import strategiesData from "@/data/strategies.json";
import { MathArchiveApp } from "@/components/MathArchiveApp";
import type { AnalyticsDataset } from "@/types/analytics";
import type { StrategiesDataset } from "@/types/strategies";

export default function HomePage() {
  return (
    <MathArchiveApp
      data={analyticsData as unknown as AnalyticsDataset}
      strategies={strategiesData as unknown as StrategiesDataset}
    />
  );
}
