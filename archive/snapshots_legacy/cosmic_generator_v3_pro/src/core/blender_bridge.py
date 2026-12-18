# (C) Rebeldía Cósmica | Cosmic Generator V3.0 Pro
# Puente automático hacia Blender 4.x: genera un script .py con escena 2.5D/3D completa,
# fondo con tu video físico V3, personajes recortados, audio FLAC y keyframes de 3 Actos.

import json
import os
import numpy as np

BLENDER_SCRIPT_TEMPLATE = '# -*- coding: utf-8 -*-\n# Generado automáticamente por Cosmic Generator V3.0 Pro (Rebeldía Cósmica)\n# Ejecutar en Blender 4.x:\n#   blender --python "__SCRIPT_NAME__"\n\nimport bpy\nimport json\nimport math\nimport os\n\nAUDIO_PATH = r"__AUDIO_PATH__"\nBG_VIDEO_PATH = r"__BG_VIDEO_PATH__"\nSPRITES_DIR = r"__SPRITES_DIR__"\nENVELOPES_JSON = r"__ENVELOPES_JSON__"\n\nwith open(ENVELOPES_JSON, "r", encoding="utf-8") as f:\n    ENV = json.load(f)\n\nFPS = int(ENV["fps"])\nTOTAL_FRAMES = int(ENV["total_frames"])\nACT_BOUNDS = ENV["act_boundaries_sec"]\nKEYFRAMES = ENV["keyframes"]\n\n# 1. Limpiar escena\nbpy.ops.wm.read_factory_settings(use_empty=True)\nscene = bpy.context.scene\nengines_avail = [e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items]\nscene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines_avail else "BLENDER_EEVEE"\nscene.render.resolution_x = 1920\nscene.render.resolution_y = 1080\nscene.render.fps = FPS\nscene.frame_start = 1\nscene.frame_end = TOTAL_FRAMES\n\ntry:\n    scene.view_settings.view_transform = "AgX"\nexcept Exception:\n    scene.view_settings.view_transform = "Filmic"\n\nworld = bpy.data.worlds.new("CosmicVoid")\nscene.world = world\nworld.use_nodes = True\nbg_node = world.node_tree.nodes.get("Background")\nif bg_node:\n    bg_node.inputs[0].default_value = (0.005, 0.002, 0.012, 1.0)\n\n# 2. Cámara con lente angular cinematográfica\ncam_data = bpy.data.cameras.new("CosmicCam")\ncam_data.lens = 24.0\ncam_obj = bpy.data.objects.new("CosmicCam", cam_data)\nscene.collection.objects.link(cam_obj)\ncam_obj.location = (0.0, -9.5, 0.0)\ncam_obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)\nscene.camera = cam_obj\n\n\ndef create_emissive_plane(name, image_or_movie_path, location, scale_xyz, is_movie=False):\n    bpy.ops.mesh.primitive_plane_add(size=2.0, location=location)\n    obj = bpy.context.active_object\n    obj.name = name\n    obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)\n    obj.scale = scale_xyz\n\n    mat = bpy.data.materials.new(name + "_Mat")\n    mat.use_nodes = True\n    nt = mat.node_tree\n    nt.nodes.clear()\n\n    out_node = nt.nodes.new("ShaderNodeOutputMaterial")\n    mix_node = nt.nodes.new("ShaderNodeMixShader")\n    transp_node = nt.nodes.new("ShaderNodeBsdfTransparent")\n    emit_node = nt.nodes.new("ShaderNodeEmission")\n    emit_node.inputs["Strength"].default_value = 1.15\n\n    tex_node = nt.nodes.new("ShaderNodeTexImage")\n    if image_or_movie_path and os.path.exists(image_or_movie_path):\n        img = bpy.data.images.load(image_or_movie_path)\n        if is_movie:\n            img.source = "MOVIE"\n            tex_node.image_user.frame_duration = TOTAL_FRAMES\n            tex_node.image_user.use_auto_refresh = True\n            tex_node.image_user.use_cyclic = True\n        tex_node.image = img\n\n    nt.links.new(tex_node.outputs["Color"], emit_node.inputs["Color"])\n    nt.links.new(tex_node.outputs["Alpha"], mix_node.inputs["Fac"])\n    nt.links.new(transp_node.outputs["BSDF"], mix_node.inputs[1])\n    nt.links.new(emit_node.outputs["Emission"], mix_node.inputs[2])\n    nt.links.new(mix_node.outputs["Shader"], out_node.inputs["Surface"])\n\n    if hasattr(mat, "blend_method"):\n        mat.blend_method = "BLEND"\n    obj.data.materials.append(mat)\n    return obj\n\n\n# 3. Fondo 3D con tu video físico V3\nif BG_VIDEO_PATH and os.path.exists(BG_VIDEO_PATH):\n    create_emissive_plane("Cosmic_Physics_BG", BG_VIDEO_PATH, (0.0, 6.0, 0.0), (14.5, 8.2, 1.0), is_movie=True)\n\n# 4. Personajes 2.5D con profundidad Z real\ndef find_sprite(names):\n    for n in names:\n        p = os.path.join(SPRITES_DIR, n)\n        if os.path.exists(p):\n            return p\n    return ""\n\nprot_obj = None\nlunar_obj = None\neclipse_obj = None\n\np_prot = find_sprite(["protagonist.png", "protagonista.png", "ref_protagonista_act1.png"])\nif p_prot:\n    prot_obj = create_emissive_plane("Protagonista_25D", p_prot, (-2.2, -1.0, 0.0), (2.2, 2.2, 1.0))\n\np_lunar = find_sprite(["lunar_girl.png", "chica_lunar.png", "ref_chica_lunar_act2.png"])\nif p_lunar:\n    lunar_obj = create_emissive_plane("ChicaLunar_25D", p_lunar, (2.4, 0.5, 0.2), (2.5, 2.5, 1.0))\n\np_ecl = find_sprite(["eclipse.png", "ref_eclipse.png"])\nif p_ecl:\n    eclipse_obj = create_emissive_plane("Eclipse_25D", p_ecl, (0.0, 2.2, 0.0), (3.2, 3.2, 1.0))\nelse:\n    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.5, location=(0.0, 2.5, 0.0))\n    eclipse_obj = bpy.context.active_object\n    eclipse_obj.name = "Eclipse_3D_Core"\n    mat_blk = bpy.data.materials.new("EclipseBlack")\n    mat_blk.use_nodes = True\n    mat_blk.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0)\n    eclipse_obj.data.materials.append(mat_blk)\n\n# 5. Animación audio-reactiva (cámara + personajes)\nfor f_idx, kick, harm in KEYFRAMES:\n    frame = f_idx + 1\n    t = f_idx / float(FPS)\n    cam_data.lens = 24.0 - kick * 4.5\n    cam_data.keyframe_insert(data_path="lens", frame=frame)\n    cam_obj.location.x = math.sin(t * 0.6) * 0.45\n    cam_obj.location.z = math.cos(t * 0.45) * 0.25\n    cam_obj.keyframe_insert(data_path="location", frame=frame)\n\n    if prot_obj:\n        prot_obj.location.x = (-0.2 if t < ACT_BOUNDS[1] else -2.2) + math.sin(t * 1.1) * 0.6\n        prot_obj.location.z = math.cos(t * 1.5) * 0.5\n        prot_obj.scale = (2.2 + kick * 0.35, 2.2 - kick * 0.22, 1.0)\n        prot_obj.keyframe_insert(data_path="location", frame=frame)\n        prot_obj.keyframe_insert(data_path="scale", frame=frame)\n\n    if lunar_obj:\n        visible = 1.0 if t >= ACT_BOUNDS[1] else 0.001\n        lunar_obj.location.x = 2.2 + math.cos(t * 0.9) * 0.55\n        lunar_obj.location.z = math.sin(t * 1.3) * 0.55\n        lunar_obj.scale = (2.5 * visible + harm * 0.3 * visible, 2.5 * visible, 1.0)\n        lunar_obj.keyframe_insert(data_path="location", frame=frame)\n        lunar_obj.keyframe_insert(data_path="scale", frame=frame)\n\n# 6. Compositor con Glare (Fog Glow)\nscene.use_nodes = True\ntree = scene.node_tree\ntree.nodes.clear()\nrl = tree.nodes.new("CompositorNodeRLayers")\nglare = tree.nodes.new("CompositorNodeGlare")\nglare.glare_type = "FOG_GLOW"\nglare.threshold = 0.75\nglare.size = 7\ncomp = tree.nodes.new("CompositorNodeComposite")\ntree.links.new(rl.outputs["Image"], glare.inputs["Image"])\ntree.links.new(glare.outputs["Image"], comp.inputs["Image"])\n\n# 7. Audio FLAC en el Sequencer\nif AUDIO_PATH and os.path.exists(AUDIO_PATH):\n    if not scene.sequence_editor:\n        scene.sequence_editor_create()\n    scene.sequence_editor.sequences.new_sound("MasterAudio", AUDIO_PATH, channel=1, frame_start=1)\n\nprint("Escena 2.5D/3D de Chica Lunar creada en Blender con éxito.")\n'


def export_blender_scene_script(
    output_script_path: str,
    audio_path: str,
    bg_video_path: str = "",
    sprites_dir: str = "assets/chica_lunar",
    audio_data: dict = None,
    fps: int = 24,
    act_boundaries_sec=(0.0, 71.0, 158.0),
) -> str:
    parent = os.path.dirname(os.path.abspath(output_script_path))
    if parent:
        os.makedirs(parent, exist_ok=True)

    if audio_data and "total_frames" in audio_data:
        total_frames = int(audio_data["total_frames"])
        kick_arr = audio_data.get("sub_kick", audio_data.get("rms_perc", np.zeros(total_frames)))
        harm_arr = audio_data.get("mid_vocal", audio_data.get("rms_harm", np.zeros(total_frames)))
        keyframes = [
            [int(i), round(float(kick_arr[i]), 3), round(float(harm_arr[i]), 3)]
            for i in range(0, min(total_frames, len(kick_arr)), 2)
        ]
    else:
        total_frames = int(255 * fps)
        keyframes = [[i, round(0.5 + 0.5 * np.sin(i * 0.2), 3), 0.5] for i in range(0, total_frames, 4)]

    data_json_path = os.path.splitext(output_script_path)[0] + "_envelopes.json"
    with open(data_json_path, "w", encoding="utf-8") as f:
        json.dump({
            "fps": fps,
            "total_frames": total_frames,
            "act_boundaries_sec": list(act_boundaries_sec),
            "keyframes": keyframes,
        }, f)

    script = (
        BLENDER_SCRIPT_TEMPLATE
        .replace("__SCRIPT_NAME__", os.path.basename(output_script_path))
        .replace("__AUDIO_PATH__", os.path.abspath(audio_path).replace("\\", "/") if audio_path else "")
        .replace("__BG_VIDEO_PATH__", os.path.abspath(bg_video_path).replace("\\", "/") if bg_video_path else "")
        .replace("__SPRITES_DIR__", os.path.abspath(sprites_dir).replace("\\", "/") if sprites_dir else "")
        .replace("__ENVELOPES_JSON__", os.path.abspath(data_json_path).replace("\\", "/"))
    )

    with open(output_script_path, "w", encoding="utf-8") as f:
        f.write(script)
    return output_script_path
