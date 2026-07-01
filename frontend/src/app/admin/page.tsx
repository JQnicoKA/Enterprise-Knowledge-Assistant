import { DocumentsTable } from "@/components/DocumentsTable";
import { UploadPanel } from "@/components/UploadPanel";

export default function AdminPage() {
  return (
    <div className="grid gap-6 lg:grid-cols-3">
      <div className="lg:col-span-2">
        <DocumentsTable />
      </div>
      <div>
        <UploadPanel />
      </div>
    </div>
  );
}
