"""
Compatibility patch for SHAP TreeExplainer with XGBoost 3.x.
In XGBoost 3.x, learner_model_param['base_score'] in UBJSON is serialized
as a bracketed string '[5E-1]', which shap 0.49.x tries to parse directly with float().
This patch transparently unwraps bracketed numeric strings.
"""
import builtins
import io
import shap.explainers._tree as st

def apply_shap_xgboost_patch():
    if getattr(st.XGBTreeModelLoader, "_coldguard_patched", False):
        return

    orig_init = st.XGBTreeModelLoader.__init__

    def patched_init(self, xgb_model):
        try:
            orig_init(self, xgb_model)
        except ValueError as e:
            if "could not convert string to float" in str(e):
                orig_float = builtins.float
                def custom_float(x):
                    if isinstance(x, str) and x.startswith("[") and x.endswith("]"):
                        return orig_float(x.strip("[]"))
                    return orig_float(x)
                
                builtins.float = custom_float
                try:
                    orig_init(self, xgb_model)
                finally:
                    builtins.float = orig_float
            else:
                raise e

    st.XGBTreeModelLoader.__init__ = patched_init
    st.XGBTreeModelLoader._coldguard_patched = True

apply_shap_xgboost_patch()
