{
  pkgs ? import <nixpkgs> { },
}:

pkgs.mkShell {
  name = "ZAE-Tasks-DevEnv";

  PROJECT_ROOT = builtins.toString ./.;
  ZAE_TASKRUNNER_PATH = "zae-taskrunner";

  buildInputs = [
    (pkgs.python312.withPackages (ps: [ ps.pip ]))
    pkgs.stdenv.cc.cc.lib # need libstdc++.so.6
  ];

  shellHook = ''
    # Uncomment this block if you want a temp PyVenv
    #export TMPDIR=/tmp
    #export "LD_LIBRARY_PATH=${pkgs.stdenv.cc.cc.lib}/lib:$LD_LIBRARY_PATH"
    #export VENV_DIR=$(mktemp -d)
    #python -m venv $VENV_DIR
    #source $VENV_DIR/bin/activate

    python -m venv .venv
    source .venv/bin/activate
    pip install -r ../$ZAE_TASKRUNNER_PATH/requirements.txt
    echo "Virtual environment is ready and activated in $VENV_DIR."

    # Append Taskrunner to venv
    export PYTHONPATH="$PROJECT_ROOT/../$ZAE_TASKRUNNER_PATH:$PYTHONPATH"
  '';
}
