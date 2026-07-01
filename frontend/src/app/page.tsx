import { ChatPanel } from "@/components/ChatPanel";
import { UploadPanel } from "@/components/UploadPanel";

export default function HomePage() {
  return (
    <div className="grid gap-6 lg:grid-cols-3">
      <div className="lg:col-span-2">
        <ChatPanel />
      </div>
      <div className="space-y-6">
        <UploadPanel />
        <div className="rounded-xl border border-slate-200 bg-white p-4 text-sm text-slate-500">
          <p className="mb-1 font-medium text-slate-700">How it works</p>
          <p>
            Add documents, then ask questions. Answers are grounded in your
            content and cite their sources, with a confidence score and response
            time.
          </p>
        </div>
      </div>
    </div>
  );
}
