use zed::serde_json::{self, json, Value};
use zed_extension_api as zed;

struct OrustExtension;

const ADAPTER: &str = "orust-lldb";

fn request_kind(value: &Value) -> Result<zed::StartDebuggingRequestArgumentsRequest, String> {
    match value.get("request").and_then(Value::as_str) {
        Some("launch") => Ok(zed::StartDebuggingRequestArgumentsRequest::Launch),
        Some("attach") => Ok(zed::StartDebuggingRequestArgumentsRequest::Attach),
        _ => Err("ORust debugger requires request to be launch or attach".into()),
    }
}

fn find_lldb(worktree: &zed::Worktree) -> Option<String> {
    if let Some(path) = worktree.which("lldb-dap") {
        return Some(path);
    }
    let xcrun = worktree.which("xcrun")?;
    let output = zed::process::Command::new(xcrun)
        .args(["--find", "lldb-dap"])
        .envs(worktree.shell_env())
        .output()
        .ok()?;
    if output.status != Some(0) {
        return None;
    }
    let path = String::from_utf8(output.stdout).ok()?;
    let path = path.trim();
    (!path.is_empty()).then(|| path.to_owned())
}

impl zed::Extension for OrustExtension {
    fn new() -> Self {
        Self
    }

    fn language_server_command(
        &mut self,
        _language_server_id: &zed::LanguageServerId,
        worktree: &zed::Worktree,
    ) -> zed::Result<zed::Command> {
        let command = worktree
            .which("orust-lsp")
            .ok_or("Install orust-lsp and add it to the worktree PATH")?;
        Ok(zed::Command {
            command,
            args: vec![],
            env: worktree.shell_env(),
        })
    }

    fn get_dap_binary(
        &mut self,
        adapter_name: String,
        config: zed::DebugTaskDefinition,
        user_provided_debug_adapter_path: Option<String>,
        worktree: &zed::Worktree,
    ) -> zed::Result<zed::DebugAdapterBinary> {
        if adapter_name != ADAPTER {
            return Err(format!("Unknown debug adapter: {adapter_name}"));
        }
        let value: Value = serde_json::from_str(&config.config).map_err(|e| e.to_string())?;
        let request = request_kind(&value)?;
        let command = user_provided_debug_adapter_path
            .or_else(|| find_lldb(worktree))
            .ok_or("Install lldb-dap or configure its path in Zed")?;
        Ok(zed::DebugAdapterBinary {
            command: Some(command),
            arguments: vec![],
            envs: worktree.shell_env(),
            cwd: None,
            connection: None,
            request_args: zed::StartDebuggingRequestArguments {
                configuration: config.config,
                request,
            },
        })
    }

    fn dap_request_kind(
        &mut self,
        adapter_name: String,
        config: Value,
    ) -> zed::Result<zed::StartDebuggingRequestArgumentsRequest> {
        if adapter_name != ADAPTER {
            return Err(format!("Unknown debug adapter: {adapter_name}"));
        }
        request_kind(&config)
    }

    fn dap_config_to_scenario(
        &mut self,
        config: zed::DebugConfig,
    ) -> zed::Result<zed::DebugScenario> {
        if config.adapter != ADAPTER {
            return Err(format!("Unknown debug adapter: {}", config.adapter));
        }
        let mut value = match config.request {
            zed::DebugRequest::Launch(launch) => json!({
                "request": "launch",
                "program": launch.program,
                "cwd": launch.cwd,
                "args": launch.args,
                "env": launch.envs.into_iter().collect::<std::collections::BTreeMap<_, _>>(),
            }),
            zed::DebugRequest::Attach(attach) => json!({
                "request": "attach",
                "pid": attach.process_id,
            }),
        };
        if let Some(stop) = config.stop_on_entry {
            value["stopOnEntry"] = json!(stop);
        }
        Ok(zed::DebugScenario {
            label: config.label,
            adapter: config.adapter,
            build: None,
            config: value.to_string(),
            tcp_connection: None,
        })
    }

    fn dap_locator_create_scenario(
        &mut self,
        locator_name: String,
        mut task: zed::TaskTemplate,
        label: String,
        adapter: String,
    ) -> Option<zed::DebugScenario> {
        let executable = task.command.rsplit(['/', '\\']).next()?;
        if locator_name != "orust-build"
            || adapter != ADAPTER
            || !matches!(executable, "orust" | "orust.exe")
            || !matches!(task.args.first().map(String::as_str), Some("build" | "run"))
            || task.args.iter().any(|arg| arg == "--")
        {
            return None;
        }
        task.args[0] = "build".into();
        Some(zed::DebugScenario {
            label,
            adapter,
            build: Some(zed::BuildTaskDefinition::Template(
                zed::BuildTaskDefinitionTemplatePayload {
                    locator_name: Some(locator_name),
                    template: task,
                },
            )),
            config: "{}".into(),
            tcp_connection: None,
        })
    }

    fn run_dap_locator(
        &mut self,
        locator_name: String,
        task: zed::TaskTemplate,
    ) -> zed::Result<zed::DebugRequest> {
        if locator_name != "orust-build" {
            return Err(format!("Unknown debug locator: {locator_name}"));
        }
        let cwd = task
            .cwd
            .ok_or("Set the ORust build task cwd to the project root")?;
        let manifest = format!(
            "{}/target/rust/Cargo.toml",
            cwd.trim_end_matches(['/', '\\'])
        );
        let output = zed::process::Command::new("cargo")
            .args([
                "metadata",
                "--format-version",
                "1",
                "--no-deps",
                "--offline",
                "--manifest-path",
                &manifest,
            ])
            .envs(task.env)
            .output()?;
        if output.status != Some(0) {
            return Err(String::from_utf8_lossy(&output.stderr).into_owned());
        }
        let metadata: Value = serde_json::from_slice(&output.stdout).map_err(|e| e.to_string())?;
        let target_dir = metadata["target_directory"]
            .as_str()
            .ok_or("Missing Cargo target directory")?;
        let binary = metadata["packages"]
            .as_array()
            .into_iter()
            .flatten()
            .filter_map(|package| package["targets"].as_array())
            .flatten()
            .find(|target| {
                target["kind"]
                    .as_array()
                    .is_some_and(|kinds| kinds.iter().any(|kind| kind == "bin"))
            })
            .and_then(|target| target["name"].as_str())
            .ok_or("The generated project has no executable target")?;
        let suffix = if matches!(zed::current_platform().0, zed::Os::Windows) {
            ".exe"
        } else {
            ""
        };
        Ok(zed::DebugRequest::Launch(zed::LaunchRequest {
            program: format!("{target_dir}/debug/{binary}{suffix}"),
            cwd: Some(cwd),
            args: vec![],
            envs: vec![],
        }))
    }
}

zed::register_extension!(OrustExtension);

#[cfg(test)]
mod tests {
    use super::*;
    use zed::Extension;

    #[test]
    fn request_kind_requires_a_known_request() {
        assert!(matches!(
            request_kind(&json!({"request": "launch"})),
            Ok(zed::StartDebuggingRequestArgumentsRequest::Launch)
        ));
        assert!(matches!(
            request_kind(&json!({"request": "attach"})),
            Ok(zed::StartDebuggingRequestArgumentsRequest::Attach)
        ));
        assert!(request_kind(&json!({"request": "other"})).is_err());
    }

    #[test]
    fn locator_only_converts_orust_tasks() {
        let task = zed::TaskTemplate {
            label: "Run".into(),
            command: "orust".into(),
            args: vec!["run".into(), "main.or".into()],
            env: vec![],
            cwd: Some("/project".into()),
        };
        let scenario = OrustExtension
            .dap_locator_create_scenario("orust-build".into(), task, "Run".into(), ADAPTER.into())
            .unwrap();
        let Some(zed::BuildTaskDefinition::Template(build)) = scenario.build else {
            panic!("Expected a build task");
        };
        assert_eq!(build.template.args[0], "build");
    }
}
