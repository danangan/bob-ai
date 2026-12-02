import type { ModelList } from "@/api";
import { Button } from "@/components/ui/button";
import { settingsPageHref } from "@/hooks/useHashRoute";
import { modelProblem } from "@/lib/models";
import { cn } from "@/lib/utils";
import { RemoteSelect } from "./RemoteSelect";

interface Props {
  models: ModelList | null;
  value: string;
  onChange: (model: string) => void;
  error: string | null;
  onRetry: () => void;
  compact?: boolean;
}

export function ModelSelect({
  models,
  value,
  onChange,
  error,
  onRetry,
  compact,
}: Props) {
  const problem = modelProblem(models);
  if (problem) {
    return (
      <div className="grid gap-2">
        {!compact && <p className="text-sm font-medium">Model</p>}
        <div
          role="alert"
          className={cn(
            "flex flex-wrap items-center gap-x-2 gap-y-1",
            compact ? "px-2.5 text-xs" : "text-sm",
            models?.problem === "unreachable"
              ? "text-destructive"
              : "text-muted-foreground",
          )}
        >
          <span>{problem}</span>
          <a
            href={settingsPageHref("general")}
            className="text-foreground underline underline-offset-2"
          >
            Open settings
          </a>
          {models?.problem === "unreachable" && (
            <Button type="button" variant="ghost" size="xs" onClick={onRetry}>
              Retry
            </Button>
          )}
        </div>
      </div>
    );
  }

  const names = models
    ? [...new Set([models.default, ...models.models].filter((m) => m !== null))]
    : [];
  return (
    <RemoteSelect
      id="model"
      label="Model"
      value={value}
      onChange={onChange}
      options={names.map((model) => ({
        value: model,
        label: model === models?.default ? `${model} (default)` : model,
      }))}
      placeholder="Loading models…"
      searchPlaceholder="Search models…"
      error={error}
      onRetry={onRetry}
      compact={compact}
    />
  );
}
