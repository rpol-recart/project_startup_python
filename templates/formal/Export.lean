import AppSpec.Spec.Core
import AppSpec.Models.CoreModel

open AppSpec.Models

def renderPythonSpec : String :=
  String.intercalate "\n" [
    "\"\"\"Автосгенерировано из formal/Export.lean. Не редактировать вручную!\"\"\"",
    "",
    "MAX_RETRIES_MIN: int = 1  # [КОНТРАКТ] нижняя граница ValidConfig.maxRetries",
    "MAX_RETRIES_MAX: int = 10  # [КОНТРАКТ] верхняя граница ValidConfig.maxRetries",
    "BASE_DELAY_MS_MIN: int = 10  # [КОНТРАКТ] нижняя граница ValidConfig.baseDelayMs",
    s!"DEFAULT_MAX_RETRIES: int = {defaultConfig.maxRetries}  # [КОНТРАКТ] defaultConfig.maxRetries",
    s!"DEFAULT_BASE_DELAY_MS: int = {defaultConfig.baseDelayMs}  # [КОНТРАКТ] defaultConfig.baseDelayMs",
    s!"DEFAULT_MAX_DELAY_MS: int = {defaultConfig.maxDelayMs}  # [КОНТРАКТ] defaultConfig.maxDelayMs",
    ""
  ]

def main (args : List String) : IO Unit := do
  let content := renderPythonSpec
  match args with
  | [outPath] => IO.FS.writeFile outPath content
  | []        => IO.print content
  | _         => throw (IO.userError "Usage: export-spec [output_path]")
