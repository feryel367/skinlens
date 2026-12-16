import pytest

torch = pytest.importorskip('torch')

from entrainer import ARCHITECTURES, CLASSES, PourExport, creer_modele  # noqa: E402


@pytest.mark.parametrize('architecture', ARCHITECTURES)
@torch.no_grad()
def test_carte_exacte_pour_chaque_architecture(architecture):
    """La moyenne de la carte (poids × activations) plus le biais redonne le logit.

    C'est ce qui permet au service de calculer la carte d'attention sans gradient.
    """
    modele = PourExport(creer_modele(architecture, preentraine=False).eval())
    logits, activations = modele(torch.rand(1, 3, 224, 224))

    lineaire = modele.modele.classifier[1]
    cartes = torch.einsum('kc,chw->khw', lineaire.weight, activations[0])
    reconstruits = cartes.mean(dim=(1, 2)) + lineaire.bias

    assert logits.shape == (1, len(CLASSES))
    assert torch.allclose(reconstruits, logits[0], atol=1e-4)


# UNIT-ML05 : le fichier ONNX donne les mêmes logits que PyTorch, et le modèle reste en évaluation
@torch.no_grad()
def test_export_onnx_fidele(tmp_path):
    ort = pytest.importorskip('onnxruntime')
    from entrainer import exporter

    modele = creer_modele('mobilenet_v3', preentraine=False).eval()
    image = torch.rand(2, 3, 96, 96)
    attendu = modele(image).numpy()

    exporter(modele, 1.0, 'essai', tmp_path, 96, seuil_ood=None)
    obtenu = ort.InferenceSession(str(tmp_path / 'modele.onnx')).run(
        ['logits'], {'image': image.numpy()}
    )[0]

    assert not modele.training
    assert abs(attendu - obtenu).max() < 1e-3
