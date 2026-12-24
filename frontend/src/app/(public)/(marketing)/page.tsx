import { HomeView, loadHome } from "@/app/(public)/(marketing)/home-view";

/** The homepage. It renders without the latest posts when the backend is down. */
export default async function HomePage(): Promise<React.ReactElement> {
  return <HomeView {...await loadHome()} />;
}
