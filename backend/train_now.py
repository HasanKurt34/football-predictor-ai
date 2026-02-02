from ml.trainer import train_full_pipeline

# Train with real data
results = train_full_pipeline(['PL'], [2024])

if results:
    print('\n========================================')
    print('TRAINING SUCCESSFUL!')
    print('========================================')
    print(f"Accuracy: {results['accuracy']:.2%}")
    print(f"CV Score: {results['cv_mean']:.2%}")
else:
    print('Training failed')
